from datetime import date, timedelta
from decimal import Decimal

import pytest
from django.utils import timezone

from apps.asignaciones import services as asignaciones
from apps.core.exceptions import ReglaDeNegocio
from apps.inventario.models import Bien, Entrada, Movimiento
from apps.inventario.services import ItemEntrada, registrar_entrada
from apps.mantenimientos import services
from apps.mantenimientos.models import Mantenimiento
from apps.mantenimientos.services import sumar_meses
from apps.prestamos.services import prestar
from apps.usuarios.roles import Rol
from tests.conftest import cliente_de

pytestmark = pytest.mark.django_db
URL = "/api/mantenimientos/"
T = Mantenimiento.Tipo


@pytest.fixture
def bienes(usuario, categoria, sala) -> list[Bien]:
    entrada = registrar_entrada(
        usuario=usuario,
        tipo=Entrada.Tipo.DOTACION_SED,
        fecha=date(2026, 2, 1),
        origen="Secretaría",
        items=[ItemEntrada(nombre="Portátil", categoria=categoria, ubicacion=sala, cantidad=2)],
    )
    return list(entrada.bienes.order_by("codigo"))


def _programar(bien: Bien, usuario, **extra) -> Mantenimiento:
    datos = {
        "tipo": T.PREVENTIVO,
        "fecha_programada": timezone.localdate(),
        "descripcion": "Limpieza",
    }
    return services.programar(bien=bien, usuario=usuario, **{**datos, **extra})


def test_sumar_meses_respeta_fin_de_mes() -> None:
    assert sumar_meses(date(2026, 1, 31), 1) == date(2026, 2, 28)
    assert sumar_meses(date(2026, 11, 15), 3) == date(2027, 2, 15)


def test_ciclo_completo_cambia_estado_y_reprograma(usuario, bienes) -> None:
    m = _programar(bienes[0], usuario, cada_meses=6)
    services.iniciar(mantenimiento=m, usuario=usuario)
    services.terminar(
        mantenimiento=m,
        usuario=usuario,
        resultado="Listo",
        estado_final="regular",
        costo=Decimal("50000"),
    )

    m.refresh_from_db()
    bienes[0].refresh_from_db()
    assert m.estado == Mantenimiento.Estado.TERMINADO
    assert bienes[0].estado == "regular"
    assert (
        Movimiento.objects.filter(bien=bienes[0], tipo=Movimiento.Tipo.MANTENIMIENTO).count() == 2
    )
    siguiente = Mantenimiento.objects.get(estado=Mantenimiento.Estado.PROGRAMADO)
    assert siguiente.fecha_programada == sumar_meses(timezone.localdate(), 6)


def test_en_mantenimiento_no_se_presta_ni_se_asigna(usuario, bienes, crear_usuario) -> None:
    m = _programar(bienes[0], usuario)
    services.iniciar(mantenimiento=m, usuario=usuario)
    docente = crear_usuario("docente1", Rol.DOCENTE)

    with pytest.raises(ReglaDeNegocio, match="mantenimiento"):
        prestar(
            solicitante=docente,
            entregado_por=usuario,
            fecha_limite=timezone.now() + timedelta(hours=1),
            codigos=[bienes[0].codigo],
        )
    with pytest.raises(ReglaDeNegocio, match="mantenimiento"):
        asignaciones.asignar(persona=docente, codigos=[bienes[0].codigo], usuario=usuario)


def test_no_inicia_si_esta_prestado(usuario, bienes, crear_usuario) -> None:
    prestar(
        solicitante=crear_usuario("docente1", Rol.DOCENTE),
        entregado_por=usuario,
        fecha_limite=timezone.now() + timedelta(hours=1),
        codigos=[bienes[0].codigo],
    )
    m = _programar(bienes[0], usuario)
    with pytest.raises(ReglaDeNegocio, match="prestado"):
        services.iniciar(mantenimiento=m, usuario=usuario)


def test_reglas_de_programar_y_cancelar(usuario, bienes) -> None:
    with pytest.raises(ReglaDeNegocio, match="preventivos"):
        _programar(bienes[0], usuario, tipo=T.CORRECTIVO, cada_meses=3)
    m = _programar(bienes[0], usuario)
    services.cancelar(mantenimiento=m, motivo="Ya no hace falta")
    with pytest.raises(ReglaDeNegocio, match="cancelado"):
        services.iniciar(mantenimiento=m, usuario=usuario)


def test_api_programa_lista_atrasados_y_resume(api, usuario, bienes) -> None:
    respuesta = api.post(
        URL,
        {
            "codigo": bienes[0].codigo.lower(),
            "tipo": "preventivo",
            "fecha_programada": str(timezone.localdate() - timedelta(days=3)),
            "descripcion": "Revisión",
        },
        format="json",
    )
    assert respuesta.status_code == 201, respuesta.data
    assert respuesta.data["atrasado"] is True

    atrasados = api.get(URL, {"estado": "atrasados"}).data
    assert [m["codigo"] for m in atrasados["results"]] == [bienes[0].codigo]
    assert api.get(f"{URL}resumen/").data["atrasados"] == 1

    pk = respuesta.data["id"]
    assert api.post(f"{URL}{pk}/iniciar/").data["estado"] == "en_curso"
    terminado = api.post(
        f"{URL}{pk}/terminar/",
        {"resultado": "Bien", "estado_final": "bueno", "costo": "1000"},
        format="json",
    )
    assert terminado.data["estado"] == "terminado"
    assert api.post(f"{URL}{pk}/iniciar/").status_code == 400


def test_docente_no_programa(crear_usuario, bienes) -> None:
    docente = cliente_de(crear_usuario("docente1", Rol.DOCENTE))
    respuesta = docente.post(
        URL,
        {
            "codigo": bienes[0].codigo,
            "tipo": "preventivo",
            "fecha_programada": "2026-12-01",
            "descripcion": "x",
        },
        format="json",
    )
    assert respuesta.status_code == 403

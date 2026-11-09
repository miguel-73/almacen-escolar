from datetime import date, timedelta

import pytest
from django.utils import timezone

from apps.asignaciones import services
from apps.asignaciones.actas import pendientes_de
from apps.core.exceptions import ReglaDeNegocio
from apps.inventario.models import Bien, Entrada, Movimiento
from apps.inventario.services import ItemEntrada, registrar_entrada
from apps.prestamos.services import prestar
from apps.usuarios.roles import Rol
from tests.conftest import cliente_de

pytestmark = pytest.mark.django_db
URL = "/api/asignaciones/"


@pytest.fixture
def codigos(usuario, categoria, sala) -> list[str]:
    entrada = registrar_entrada(
        usuario=usuario,
        tipo=Entrada.Tipo.DOTACION_SED,
        fecha=date(2026, 2, 1),
        origen="Secretaría",
        items=[ItemEntrada(nombre="Portátil", categoria=categoria, ubicacion=sala, cantidad=3)],
    )
    return list(entrada.bienes.order_by("codigo").values_list("codigo", flat=True))


@pytest.fixture
def docente(crear_usuario):
    return crear_usuario("docente1", Rol.DOCENTE, first_name="Ana", last_name="Ruiz")


def test_asignar_deja_responsable_y_kardex(usuario, docente, codigos) -> None:
    asignacion = services.asignar(persona=docente, codigos=codigos[:2], usuario=usuario)

    assert asignacion.numero.startswith("ASIG-")
    assert set(Bien.objects.filter(responsable=docente).values_list("codigo", flat=True)) == set(
        codigos[:2]
    )
    assert Movimiento.objects.filter(tipo=Movimiento.Tipo.ASIGNACION).count() == 2
    assert [p[0] for p in pendientes_de(docente)] == codigos[:2]


def test_no_se_asigna_lo_asignado_ni_lo_prestado(usuario, docente, codigos, crear_usuario) -> None:
    services.asignar(persona=docente, codigos=[codigos[0]], usuario=usuario)
    otro = crear_usuario("docente2", Rol.DOCENTE)

    with pytest.raises(ReglaDeNegocio, match="Ya están asignados"):
        services.asignar(persona=otro, codigos=[codigos[0]], usuario=usuario)
    prestar(
        solicitante=otro,
        entregado_por=usuario,
        fecha_limite=timezone.now() + timedelta(hours=1),
        codigos=[codigos[1]],
    )
    with pytest.raises(ReglaDeNegocio, match="Están prestados"):
        services.asignar(persona=docente, codigos=[codigos[1]], usuario=usuario)


def test_recibir_en_parte_y_novedad_si_llega_peor(usuario, docente, codigos) -> None:
    asignacion = services.asignar(persona=docente, codigos=codigos, usuario=usuario)

    with pytest.raises(ReglaDeNegocio, match="peor estado"):
        services.recibir(
            asignacion=asignacion,
            recibido_por=usuario,
            recibidos=[services.Recibido(codigos[0], Bien.Estado.DANADO)],
        )
    services.recibir(
        asignacion=asignacion,
        recibido_por=usuario,
        recibidos=[services.Recibido(codigos[0], Bien.Estado.REGULAR, "Pantalla rayada")],
    )

    bien = Bien.objects.get(codigo=codigos[0])
    assert (bien.responsable, bien.estado) == (None, Bien.Estado.REGULAR)
    assert len(pendientes_de(docente)) == 2


def test_api_crea_recibe_y_entrega_actas(api, docente, codigos) -> None:
    creada = api.post(
        URL, {"persona": docente.id, "codigos": [c.lower() for c in codigos]}, format="json"
    )
    assert creada.status_code == 201
    asignacion = creada.json()
    assert (asignacion["total_bienes"], asignacion["pendientes"]) == (3, 3)

    acta = api.get(f"{URL}{asignacion['id']}/acta/")
    recibida = api.post(
        f"{URL}{asignacion['id']}/recibir/",
        {"items": [{"codigo": c, "estado": "bueno"} for c in codigos]},
        format="json",
    )
    paz = api.get(f"{URL}paz-y-salvo/{docente.id}/").json()
    certificado = api.get(f"{URL}paz-y-salvo/{docente.id}/", {"formato": "pdf"})

    assert acta.content[:4] == b"%PDF"
    assert recibida.json()["pendientes"] == 0
    assert paz == {"paz_y_salvo": True, "pendientes": []}
    assert certificado.content[:4] == b"%PDF"
    assert api.get(URL, {"estado": "cerradas"}).json()["count"] == 1


def test_docente_ve_solo_lo_suyo_y_su_paz_y_salvo(usuario, docente, codigos, crear_usuario) -> None:
    otro = crear_usuario("docente2", Rol.DOCENTE)
    services.asignar(persona=docente, codigos=[codigos[0]], usuario=usuario)
    services.asignar(persona=otro, codigos=[codigos[1]], usuario=usuario)
    cliente = cliente_de(docente)

    assert cliente.get(URL).json()["count"] == 1
    assert cliente.get(f"{URL}paz-y-salvo/{docente.id}/").json()["paz_y_salvo"] is False
    assert cliente.get(f"{URL}paz-y-salvo/{otro.id}/").status_code == 403
    assert cliente.post(URL, {}, format="json").status_code == 403

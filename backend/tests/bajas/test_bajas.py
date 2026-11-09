from datetime import date, timedelta

import pytest
from django.utils import timezone

from apps.bajas.models import Baja
from apps.bajas.services import dar_de_baja
from apps.core.exceptions import ReglaDeNegocio
from apps.inventario.models import Bien, Entrada, Movimiento
from apps.inventario.services import ItemEntrada, registrar_entrada
from apps.prestamos.services import prestar
from apps.usuarios.models import RegistroActividad
from apps.usuarios.roles import Rol
from tests.conftest import cliente_de

pytestmark = pytest.mark.django_db
URL = "/api/bajas/"


@pytest.fixture
def codigos(usuario, categoria, sala) -> list[str]:
    entrada = registrar_entrada(
        usuario=usuario,
        tipo=Entrada.Tipo.COMPRA,
        fecha=date(2026, 1, 10),
        origen="Proveedor",
        items=[
            ItemEntrada(
                nombre="Video beam",
                categoria=categoria,
                ubicacion=sala,
                cantidad=3,
                valor_unitario=1_890_000,
            )
        ],
    )
    return list(entrada.bienes.order_by("codigo").values_list("codigo", flat=True))


def _baja(usuario, codigos=None, **cambios):
    datos = {
        "fecha": timezone.localdate(),
        "motivo": Baja.Motivo.DANO,
        "descripcion": "Tarjeta quemada",
        "autorizada_por": "Rectoría",
        "codigos": codigos,
        "usuario": usuario,
    }
    return dar_de_baja(**{**datos, **cambios})


def test_dar_de_baja_retira_los_bienes_y_deja_kardex(usuario, codigos) -> None:
    baja = _baja(usuario, codigos[:2])

    assert baja.numero == f"BAJA-{timezone.localdate():%Y}-{baja.pk:04d}"
    assert list(Bien.objects.filter(activo=False).values_list("codigo", flat=True)) == codigos[:2]
    assert Movimiento.objects.filter(tipo=Movimiento.Tipo.BAJA).count() == 2
    assert sum(i.valor for i in baja.items.all()) == 3_780_000


@pytest.mark.parametrize(
    ("cambios", "mensaje"),
    [
        ({"codigos": []}, "al menos un código"),
        ({"codigos": ["NO-00001"]}, "No existen"),
        ({"fecha": timezone.localdate() + timedelta(days=1)}, "futura"),
        ({"descripcion": "  "}, "qué pasó"),
        ({"autorizada_por": ""}, "quién autoriza"),
    ],
)
def test_reglas(usuario, codigos, cambios, mensaje) -> None:
    with pytest.raises(ReglaDeNegocio, match=mensaje):
        _baja(usuario, **{"codigos": codigos[:1], **cambios})
    assert not Baja.objects.exists()


def test_no_se_da_de_baja_dos_veces_ni_lo_prestado(usuario, codigos, crear_usuario) -> None:
    _baja(usuario, codigos[:1])
    with pytest.raises(ReglaDeNegocio, match="Ya están dados de baja"):
        _baja(usuario, codigos[:1])
    docente = crear_usuario("docente1", Rol.DOCENTE)
    prestar(
        solicitante=docente,
        entregado_por=usuario,
        fecha_limite=timezone.now() + timedelta(hours=2),
        codigos=[codigos[1]],
    )
    with pytest.raises(ReglaDeNegocio, match="Están prestados"):
        _baja(usuario, [codigos[1]])


def test_api_crea_lista_y_entrega_el_acta(api, codigos) -> None:
    creada = api.post(
        URL,
        {
            "fecha": timezone.localdate().isoformat(),
            "motivo": "obsolescencia",
            "descripcion": "Modelos de 2012 sin repuestos",
            "autorizada_por": "Comité de inventarios",
            "codigos": [c.lower() for c in codigos[:2]],
        },
        format="json",
    )

    assert creada.status_code == 201
    datos = creada.json()
    assert (datos["total_bienes"], datos["motivo_nombre"]) == (2, "Obsolescencia")
    assert api.get(URL).json()["count"] == 1
    acta = api.get(f"{URL}{datos['id']}/acta/")
    assert acta["Content-Type"] == "application/pdf"
    assert acta.content[:4] == b"%PDF"
    ficha = api.get(f"/api/inventario/bienes/{codigos[0]}/").json()
    assert ficha["baja"]["numero"] == datos["numero"]
    assert RegistroActividad.objects.filter(descripcion="Dio de baja bienes").exists()


def test_docente_ve_pero_no_da_de_baja(codigos, crear_usuario) -> None:
    docente = cliente_de(crear_usuario("doc", Rol.DOCENTE))

    assert docente.get(URL).status_code == 200
    assert docente.post(URL, {}, format="json").status_code == 403

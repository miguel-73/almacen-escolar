import pytest
from django.utils import timezone

from apps.inventario.models import Bien, Entrada, Movimiento, Ubicacion
from apps.inventario.services import ItemEntrada, registrar_entrada

pytestmark = pytest.mark.django_db

URL = "/api/inventario/traslados/"


@pytest.fixture
def portatiles(usuario, categoria, sala) -> None:
    registrar_entrada(
        usuario=usuario,
        tipo=Entrada.Tipo.DOTACION_SED,
        fecha=timezone.localdate(),
        origen="SED",
        items=[ItemEntrada(nombre="Portátil", categoria=categoria, ubicacion=sala, cantidad=3)],
    )


def test_trasladar_cambia_ubicacion_y_deja_kardex(api, portatiles, sala, bodega) -> None:
    respuesta = api.post(
        URL,
        {"codigos": ["TEC-00001", "TEC-00002"], "destino": bodega.id, "motivo": "Mantenimiento"},
        format="json",
    )

    assert respuesta.status_code == 200
    assert {b["ubicacion"] for b in respuesta.json()} == {bodega.id}
    assert Bien.objects.get(codigo="TEC-00003").ubicacion == sala
    traslado = Movimiento.objects.get(bien__codigo="TEC-00001", tipo=Movimiento.Tipo.TRASLADO)
    assert (traslado.ubicacion_origen, traslado.ubicacion_destino) == (sala, bodega)
    assert traslado.detalle == "Traslado a Sede principal / Bodega. Mantenimiento"


def test_no_se_traslada_a_donde_ya_esta(api, portatiles, sala) -> None:
    respuesta = api.post(URL, {"codigos": ["TEC-00001"], "destino": sala.id}, format="json")

    assert respuesta.status_code == 400
    assert "Ya están en" in respuesta.json()["codigos"][0]


def test_codigo_inexistente_no_mueve_nada(api, portatiles, sala, bodega) -> None:
    cuerpo = {"codigos": ["TEC-00001", "NO-1"], "destino": bodega.id}

    respuesta = api.post(URL, cuerpo, format="json")

    assert respuesta.status_code == 400
    assert Bien.objects.get(codigo="TEC-00001").ubicacion == sala
    assert not Movimiento.objects.filter(tipo=Movimiento.Tipo.TRASLADO).exists()


def test_destino_inactivo_se_rechaza(api, portatiles, sede) -> None:
    cerrada = Ubicacion.objects.create(
        sede=sede, nombre="Aula cerrada", tipo=Ubicacion.Tipo.AULA, activo=False
    )

    respuesta = api.post(URL, {"codigos": ["TEC-00001"], "destino": cerrada.id}, format="json")

    assert respuesta.status_code == 400
    assert "destino" in respuesta.json()

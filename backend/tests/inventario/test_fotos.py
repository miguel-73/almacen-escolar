from datetime import date

import pytest

from apps.inventario.models import Bien, Entrada
from apps.inventario.services import ItemEntrada, registrar_entrada
from apps.usuarios.roles import Rol
from tests.conftest import cliente_de
from tests.test_institucion import imagen

pytestmark = pytest.mark.django_db


@pytest.fixture(autouse=True)
def media_temporal(settings, tmp_path):
    settings.MEDIA_ROOT = tmp_path


@pytest.fixture
def bien(usuario, categoria, sala) -> Bien:
    entrada = registrar_entrada(
        usuario=usuario,
        tipo=Entrada.Tipo.COMPRA,
        fecha=date(2026, 1, 10),
        origen="Proveedor",
        items=[ItemEntrada(nombre="Portátil", categoria=categoria, ubicacion=sala)],
    )
    return entrada.bienes.get()


def test_poner_cambiar_y_quitar_la_foto(api, bien) -> None:
    url = f"/api/inventario/bienes/{bien.codigo}/foto/"

    primera = api.post(url, {"foto": imagen("a.png")}, format="multipart").json()["foto"]
    segunda = api.post(url, {"foto": imagen("b.png")}, format="multipart").json()["foto"]
    sin_foto = api.delete(url).json()["foto"]

    assert primera.startswith("http://testserver/api/archivos/")
    assert segunda != primera
    assert sin_foto is None
    lista = api.get("/api/inventario/bienes/").json()["results"]
    assert lista[0]["foto"] is None


def test_foto_invalida_y_docente_sin_permiso(api, bien, crear_usuario) -> None:
    url = f"/api/inventario/bienes/{bien.codigo}/foto/"
    docente = cliente_de(crear_usuario("doc", Rol.DOCENTE))

    assert api.post(url, {}, format="multipart").status_code == 400
    assert docente.post(url, {"foto": imagen()}, format="multipart").status_code == 403
    assert docente.get(f"/api/inventario/bienes/{bien.codigo}/").status_code == 200

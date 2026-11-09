from io import BytesIO

import pytest
from django.core.files.base import ContentFile
from django.core.files.uploadedfile import SimpleUploadedFile
from PIL import Image
from rest_framework.test import APIClient

from apps.core.almacen_bd import AlmacenEnBaseDeDatos
from apps.core.models import ArchivoGuardado

pytestmark = pytest.mark.django_db


@pytest.fixture
def entrada(usuario, categoria, sala):
    from datetime import date

    from apps.inventario.models import Entrada
    from apps.inventario.services import ItemEntrada, registrar_entrada

    return registrar_entrada(
        usuario=usuario,
        tipo=Entrada.Tipo.COMPRA,
        fecha=date(2026, 1, 10),
        origen="Proveedor",
        items=[ItemEntrada(nombre="Portátil", categoria=categoria, ubicacion=sala, cantidad=1)],
    )


def test_guarda_lee_y_borra_en_la_base() -> None:
    almacen = AlmacenEnBaseDeDatos()
    nombre = almacen.save("bienes/2026/11/foto.jpg", ContentFile(b"datos-de-la-foto"))

    assert almacen.exists(nombre)
    assert almacen.size(nombre) == 16
    with almacen.open(nombre) as archivo:
        assert archivo.read() == b"datos-de-la-foto"
    # Un segundo archivo con el mismo nombre no pisa al primero.
    otro = almacen.save("bienes/2026/11/foto.jpg", ContentFile(b"otra"))
    assert otro != nombre

    almacen.delete(nombre)
    assert not almacen.exists(nombre)


def test_la_foto_de_un_bien_queda_en_la_base_y_se_puede_ver(settings, api, entrada) -> None:
    settings.STORAGES = {
        **settings.STORAGES,
        "default": {"BACKEND": "apps.core.almacen_bd.AlmacenEnBaseDeDatos"},
    }
    salida = BytesIO()
    Image.new("RGB", (30, 30), "teal").save(salida, format="PNG")
    foto = SimpleUploadedFile("foto.png", salida.getvalue(), content_type="image/png")

    url = api.post(
        "/api/inventario/bienes/TEC-00001/foto/", {"foto": foto}, format="multipart"
    ).json()["foto"]

    assert ArchivoGuardado.objects.filter(nombre__startswith="bienes/").count() == 1
    assert APIClient().get(url).status_code == 200

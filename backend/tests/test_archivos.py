from io import BytesIO

import pytest
from django.core.files.base import ContentFile
from django.core.files.storage import default_storage
from PIL import Image
from rest_framework.test import APIClient

from apps.core import archivos
from apps.core.archivos import url_firmada

pytestmark = pytest.mark.django_db


@pytest.fixture(autouse=True)
def media_temporal(settings, tmp_path):
    settings.MEDIA_ROOT = tmp_path


@pytest.fixture
def nombre() -> str:
    salida = BytesIO()
    Image.new("RGB", (10, 10), "red").save(salida, format="PNG")
    return default_storage.save("firmas/2026/11/trazo.png", ContentFile(salida.getvalue()))


def test_el_enlace_firmado_abre_sin_sesion(nombre) -> None:
    respuesta = APIClient().get(url_firmada(None, nombre))

    assert respuesta.status_code == 200
    assert respuesta["Content-Type"] == "image/png"
    assert respuesta["Cache-Control"] == "private, max-age=3600"


def test_sin_firma_alterado_o_vencido_no_abre(nombre, monkeypatch) -> None:
    cliente = APIClient()
    url = url_firmada(None, nombre)

    assert cliente.get(f"/media/{nombre}").status_code == 404
    assert cliente.get(url[:-3] + "xx/").status_code == 404
    monkeypatch.setattr(archivos, "VIGENCIA", -1)
    assert cliente.get(url).status_code == 404

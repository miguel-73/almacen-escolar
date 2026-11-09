from io import BytesIO

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from PIL import Image
from rest_framework.test import APIClient

from apps.core.models import Institucion
from apps.usuarios.models import RegistroActividad
from apps.usuarios.roles import Rol
from tests.conftest import cliente_de

pytestmark = pytest.mark.django_db
URL = "/api/institucion/"


def imagen(nombre: str = "logo.png", lado: int = 40) -> SimpleUploadedFile:
    salida = BytesIO()
    Image.new("RGB", (lado, lado), "#0f8f6a").save(salida, "PNG")
    return SimpleUploadedFile(nombre, salida.getvalue(), content_type="image/png")


@pytest.fixture(autouse=True)
def media_temporal(settings, tmp_path):
    settings.MEDIA_ROOT = tmp_path


def test_sin_sesion_solo_da_el_color(settings, crear_usuario) -> None:
    settings.ROTULO_INSTITUCION = "Colegio de Prueba"

    anonimo = APIClient().get(URL).json()
    con_sesion = cliente_de(crear_usuario("doc", Rol.DOCENTE)).get(URL).json()

    # Quien no ha iniciado sesión no sabe de qué colegio es el sistema.
    assert anonimo == {"nombre": "", "logo": None, "color": "#0f8f6a"}
    assert (con_sesion["nombre"], con_sesion["logo"]) == ("Colegio de Prueba", None)


def test_rectoria_cambia_nombre_color_y_logo(crear_usuario) -> None:
    rectoria = cliente_de(crear_usuario("rec", Rol.RECTORIA))

    respuesta = rectoria.patch(
        URL, {"nombre": " IE San José ", "color": "#2a62c9", "logo": imagen()}, format="multipart"
    )

    assert respuesta.status_code == 200
    institucion = Institucion.actual()
    assert (institucion.nombre, institucion.color) == ("IE San José", "#2a62c9")
    assert respuesta.json()["logo"].startswith("http://testserver/api/archivos/")
    assert RegistroActividad.objects.filter(descripcion="Cambió los datos del colegio").exists()


def test_quitar_logo_borra_el_archivo(crear_usuario, tmp_path) -> None:
    rectoria = cliente_de(crear_usuario("rec", Rol.RECTORIA))
    rectoria.patch(URL, {"logo": imagen()}, format="multipart")
    archivo = tmp_path / Institucion.actual().logo.name

    with pytest.MonkeyPatch.context() as parche:
        parche.setattr("django.db.transaction.on_commit", lambda f: f())
        respuesta = rectoria.patch(URL, {"quitar_logo": True}, format="json")

    assert respuesta.json()["logo"] is None
    assert not archivo.exists()


def test_validaciones_y_permisos(crear_usuario) -> None:
    rectoria = cliente_de(crear_usuario("rec", Rol.RECTORIA))
    docente = cliente_de(crear_usuario("doc", Rol.DOCENTE))

    assert rectoria.patch(URL, {"color": "verde"}, format="json").status_code == 400
    assert rectoria.patch(URL, {"nombre": "   "}, format="json").status_code == 400
    texto = SimpleUploadedFile("logo.png", b"no soy imagen", content_type="image/png")
    assert rectoria.patch(URL, {"logo": texto}, format="multipart").status_code == 400
    assert docente.patch(URL, {"nombre": "Otro"}, format="json").status_code == 403

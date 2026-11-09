import pytest
from django.contrib.auth import get_user_model

from apps.usuarios.models import RegistroActividad
from apps.usuarios.roles import Rol, rol_de
from tests.conftest import cliente_de

pytestmark = pytest.mark.django_db

URL = "/api/usuarios/"


@pytest.fixture
def rectoria(crear_usuario):
    return cliente_de(crear_usuario("rectora", Rol.RECTORIA, first_name="Ana"))


def test_crear_docente_sin_clave_no_puede_entrar(rectoria) -> None:
    respuesta = rectoria.post(
        URL,
        {"usuario": "LGomez", "nombres": "Laura", "apellidos": "Gómez", "rol": "docente"},
        format="json",
    )

    assert respuesta.status_code == 201
    datos = respuesta.json()
    assert (datos["usuario"], datos["rol_nombre"], datos["puede_entrar"]) == (
        "lgomez",
        "Docente",
        False,
    )


def test_crear_con_clave_debil_se_rechaza(rectoria) -> None:
    respuesta = rectoria.post(
        URL,
        {"usuario": "pedro", "nombres": "Pedro", "rol": "almacenista", "clave": "123"},
        format="json",
    )

    assert respuesta.status_code == 400
    assert "clave" in respuesta.json()
    assert not get_user_model().objects.filter(username="pedro").exists()


def test_usuario_repetido_se_rechaza(rectoria, crear_usuario) -> None:
    crear_usuario("pedro", Rol.DOCENTE)

    respuesta = rectoria.post(
        URL, {"usuario": "PEDRO", "nombres": "P", "rol": "docente"}, format="json"
    )

    assert respuesta.status_code == 400
    assert respuesta.json()["usuario"] == ["Ya existe un usuario con ese nombre."]


def test_cambiar_rol_deja_un_solo_rol(rectoria, crear_usuario) -> None:
    pedro = crear_usuario("pedro", Rol.DOCENTE)

    respuesta = rectoria.patch(f"{URL}{pedro.id}/", {"rol": "almacenista"}, format="json")

    assert respuesta.status_code == 200
    pedro.refresh_from_db()
    assert rol_de(pedro).name == Rol.ALMACENISTA
    assert pedro.groups.count() == 1


def test_no_puede_quitarse_su_propio_rol(crear_usuario) -> None:
    rectora = crear_usuario("rectora", Rol.RECTORIA)

    respuesta = cliente_de(rectora).patch(f"{URL}{rectora.id}/", {"activo": False}, format="json")

    assert respuesta.status_code == 400


def test_rectoria_no_toca_administradores(rectoria, crear_usuario) -> None:
    admin = crear_usuario("admin", is_staff=True)

    cuerpo = {"clave": "Otra-Clave-2026"}

    respuesta = rectoria.post(f"{URL}{admin.id}/clave/", cuerpo, format="json")

    assert respuesta.status_code == 400


def test_dar_clave_habilita_el_ingreso(rectoria, crear_usuario) -> None:
    pedro = crear_usuario("pedro", Rol.DOCENTE)
    pedro.set_unusable_password()
    pedro.save()

    cuerpo = {"clave": "Clave-Segura-2026"}

    respuesta = rectoria.post(f"{URL}{pedro.id}/clave/", cuerpo, format="json")

    assert respuesta.json()["puede_entrar"] is True


def test_filtrar_por_rol(rectoria, crear_usuario) -> None:
    crear_usuario("pedro", Rol.DOCENTE)
    crear_usuario("juana", Rol.ALMACENISTA)

    docentes = rectoria.get(URL, {"rol": "docente"}).json()

    assert [u["usuario"] for u in docentes["results"]] == ["pedro"]


def test_roles_trae_los_base_y_el_catalogo(rectoria) -> None:
    datos = rectoria.get(f"{URL}roles/").json()

    assert [r["clave"] for r in datos["roles"]] == [r.value for r in Rol]
    almacenista = next(r for r in datos["roles"] if r["clave"] == "almacenista")
    assert "prestamos.editar" in almacenista["capacidades"]
    assert almacenista["base"] is True
    assert [m["clave"] for m in datos["modulos"]][:2] == ["inventario", "prestamos"]


def test_rol_propio_solo_para_consultar(rectoria, crear_usuario) -> None:
    creado = rectoria.post(
        f"{URL}roles/",
        {"nombre": "Coordinación", "capacidades": ["inventario.ver", "mantenimientos.editar"]},
        format="json",
    )
    assert creado.status_code == 201, creado.json()
    # Editar un módulo incluye consultarlo.
    assert "mantenimientos.ver" in creado.json()["capacidades"]

    coordinador = crear_usuario("coord")
    rectoria.patch(f"{URL}{coordinador.id}/", {"rol": creado.json()["clave"]}, format="json")
    cliente = cliente_de(coordinador)
    assert cliente.get("/api/inventario/bienes/").status_code == 200
    assert cliente.post("/api/inventario/traslados/", {}, format="json").status_code == 403

    pk = creado.json()["id"]
    cambio = rectoria.patch(
        f"{URL}roles/{pk}/", {"capacidades": ["inventario.editar"]}, format="json"
    )
    assert cambio.json()["capacidades"] == ["inventario.editar", "inventario.ver"]
    assert rectoria.delete(f"{URL}roles/{pk}/").status_code == 400
    rectoria.patch(f"{URL}{coordinador.id}/", {"rol": "docente"}, format="json")
    assert rectoria.delete(f"{URL}roles/{pk}/").status_code == 204


def test_rol_base_cambia_permisos_pero_no_se_borra(rectoria, crear_usuario) -> None:
    docente = crear_usuario("doc", Rol.DOCENTE)
    roles = rectoria.get(f"{URL}roles/").json()["roles"]
    pk = next(r["id"] for r in roles if r["clave"] == "docente")

    rectoria.patch(f"{URL}roles/{pk}/", {"capacidades": ["bajas.ver"]}, format="json")

    assert cliente_de(docente).get("/api/inventario/bienes/").status_code == 403
    assert rectoria.delete(f"{URL}roles/{pk}/").status_code == 400
    assert (
        rectoria.post(
            f"{URL}roles/", {"nombre": "x", "capacidades": ["nada"]}, format="json"
        ).status_code
        == 400
    )


def test_los_cambios_quedan_en_el_registro_de_actividad(rectoria, crear_usuario) -> None:
    rectoria.post(URL, {"usuario": "pedro", "nombres": "P", "rol": "docente"}, format="json")
    rectoria.post(URL, {"usuario": "x", "nombres": "", "rol": "otro"}, format="json")
    control = cliente_de(crear_usuario("control", Rol.CONTROL_INTERNO))

    registros = control.get(f"{URL}actividad/").json()["results"]
    rechazadas = control.get(f"{URL}actividad/", {"solo_rechazadas": True}).json()["results"]

    assert [r["descripcion"] for r in registros] == ["Creó un usuario", "Creó un usuario"]
    assert registros[1]["usuario_nombre"] == "Ana"
    assert [r["codigo_respuesta"] for r in rechazadas] == [400]
    assert RegistroActividad.objects.filter(ruta="/api/usuarios/actividad/").count() == 0


def test_cada_quien_pone_su_foto(crear_usuario, settings, tmp_path) -> None:
    from io import BytesIO

    from django.core.files.uploadedfile import SimpleUploadedFile
    from PIL import Image

    settings.MEDIA_ROOT = tmp_path
    docente = cliente_de(crear_usuario("doc", Rol.DOCENTE))
    salida = BytesIO()
    Image.new("RGB", (60, 60), "teal").save(salida, format="JPEG")
    foto = SimpleUploadedFile("yo.jpg", salida.getvalue(), content_type="image/jpeg")

    puesta = docente.post("/api/auth/yo/foto/", {"foto": foto}, format="multipart")
    assert puesta.status_code == 200, puesta.json()
    assert "/api/archivos/" in puesta.json()["foto"]
    assert docente.delete("/api/auth/yo/foto/").json()["foto"] is None


def test_la_foto_sale_en_la_actividad(crear_usuario, settings, tmp_path) -> None:
    from io import BytesIO

    from django.core.files.uploadedfile import SimpleUploadedFile
    from PIL import Image

    settings.MEDIA_ROOT = tmp_path
    control = crear_usuario("control", Rol.CONTROL_INTERNO)
    cliente = cliente_de(control)
    salida = BytesIO()
    Image.new("RGB", (40, 40), "teal").save(salida, format="JPEG")
    cliente.post(
        "/api/auth/yo/foto/",
        {"foto": SimpleUploadedFile("yo.jpg", salida.getvalue(), content_type="image/jpeg")},
        format="multipart",
    )

    registro = cliente.get(f"{URL}actividad/").json()["results"][0]

    assert registro["usuario_nombre"] == "control"
    assert registro["usuario_foto"].startswith("http://testserver/api/archivos/")


def test_cada_quien_tiene_su_apariencia(crear_usuario) -> None:
    ana = cliente_de(crear_usuario("ana", Rol.DOCENTE))
    luis = cliente_de(crear_usuario("luis", Rol.DOCENTE))

    assert ana.get("/api/auth/yo/").json()["apariencia"] == {
        "color": "",
        "tema": "auto",
        "menu_plegado": False,
    }
    cambio = ana.patch(
        "/api/auth/yo/apariencia/",
        {"color": "#7C3AED", "tema": "claro", "menu_plegado": True},
        format="json",
    )

    assert cambio.json()["apariencia"] == {
        "color": "#7c3aed",
        "tema": "claro",
        "menu_plegado": True,
    }
    assert luis.get("/api/auth/yo/").json()["apariencia"]["color"] == ""
    assert (
        ana.patch("/api/auth/yo/apariencia/", {"color": "morado"}, format="json").status_code == 400
    )
    assert (
        ana.patch("/api/auth/yo/apariencia/", {"color": ""}, format="json").json()["apariencia"][
            "color"
        ]
        == ""
    )
    assert not RegistroActividad.objects.filter(ruta="/api/auth/yo/apariencia/").exists()

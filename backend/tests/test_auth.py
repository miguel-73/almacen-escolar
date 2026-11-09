import pytest
from django.contrib.auth import get_user_model
from rest_framework.test import APIClient

pytestmark = pytest.mark.django_db


@pytest.fixture
def cliente() -> APIClient:
    get_user_model().objects.create_user(
        username="rectora", password="Clave-Segura-2026", first_name="Ana", last_name="Ruiz"
    )
    return APIClient()


def _entrar(cliente: APIClient, clave: str = "Clave-Segura-2026"):
    return cliente.post("/api/auth/entrar/", {"username": "rectora", "password": clave})


def test_entrar_devuelve_tokens_y_sirven_para_la_api(cliente) -> None:
    tokens = _entrar(cliente).json()
    cliente.credentials(HTTP_AUTHORIZATION=f"Bearer {tokens['access']}")

    yo = cliente.get("/api/auth/yo/")

    assert yo.status_code == 200
    assert yo.json() == {
        "id": yo.json()["id"],
        "usuario": "rectora",
        "nombre": "Ana Ruiz",
        "rol": "",
        "rol_nombre": "Sin rol",
        "es_administrador": False,
        "capacidades": [],
        "foto": None,
        "apariencia": {"color": "", "tema": "auto", "menu_plegado": False},
    }


def test_clave_errada_devuelve_401(cliente) -> None:
    assert _entrar(cliente, "otra").status_code == 401


def test_renovar_entrega_un_access_nuevo(cliente) -> None:
    refresh = _entrar(cliente).json()["refresh"]

    respuesta = cliente.post("/api/auth/renovar/", {"refresh": refresh})

    assert respuesta.status_code == 200
    assert "access" in respuesta.json()


def test_token_invalido_devuelve_401(cliente) -> None:
    cliente.credentials(HTTP_AUTHORIZATION="Bearer basura")

    assert cliente.get("/api/auth/yo/").status_code == 401


def test_parametricas_vienen_sin_paginar(api, categoria) -> None:
    respuesta = api.get("/api/inventario/categorias/")

    assert respuesta.json() == [
        {"id": categoria.id, "nombre": "Tecnología", "prefijo": "TEC", "activo": True}
    ]


def test_el_login_queda_en_el_registro_con_el_usuario_intentado(cliente) -> None:
    from apps.usuarios.models import RegistroActividad

    _entrar(cliente, "otra")
    _entrar(cliente)

    fallido, exitoso = RegistroActividad.objects.order_by("id")
    assert (fallido.descripcion, fallido.usuario, fallido.exitosa) == (
        "Intento fallido de inicio de sesión: rectora",
        None,
        False,
    )
    assert (exitoso.descripcion, exitoso.usuario.username) == ("Inició sesión", "rectora")

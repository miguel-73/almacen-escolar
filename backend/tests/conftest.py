import pytest
from django.contrib.auth import get_user_model
from rest_framework.test import APIClient

from apps.inventario.models import Categoria, Marca, Sede, Ubicacion
from apps.usuarios.roles import Rol
from apps.usuarios.services import asignar_rol


@pytest.fixture
def crear_usuario(db):
    """Crea un usuario con el rol dado. Sin rol, no puede usar la API."""

    def crear(nombre: str, rol: Rol | None = None, **extra):
        usuario = get_user_model().objects.create_user(username=nombre, **extra)
        if rol:
            asignar_rol(usuario, rol)
        return usuario

    return crear


@pytest.fixture
def usuario(crear_usuario):
    return crear_usuario("almacenista", Rol.ALMACENISTA, password="x-Prueba-123")


def cliente_de(usuario) -> APIClient:
    cliente = APIClient()
    cliente.force_authenticate(usuario)
    return cliente


@pytest.fixture
def api(usuario) -> APIClient:
    return cliente_de(usuario)


@pytest.fixture
def categoria(db) -> Categoria:
    return Categoria.objects.create(nombre="Tecnología", prefijo="TEC")


@pytest.fixture
def categoria_deportes(db) -> Categoria:
    return Categoria.objects.create(nombre="Deportes", prefijo="DEP")


@pytest.fixture
def marca(db) -> Marca:
    return Marca.objects.create(nombre="Lenovo")


@pytest.fixture
def sede(db) -> Sede:
    return Sede.objects.create(nombre="Sede principal")


@pytest.fixture
def bodega(sede) -> Ubicacion:
    return Ubicacion.objects.create(sede=sede, nombre="Bodega", tipo=Ubicacion.Tipo.BODEGA)


@pytest.fixture
def sala(sede) -> Ubicacion:
    return Ubicacion.objects.create(
        sede=sede, nombre="Sala de sistemas 1", tipo=Ubicacion.Tipo.SALA_SISTEMAS
    )

import pytest
from django.contrib.auth import get_user_model
from django.utils import timezone

from apps.inventario.models import Bien, Entrada
from apps.inventario.services import ItemEntrada, registrar_entrada
from apps.usuarios.roles import Rol
from apps.usuarios.services import asignar_rol


@pytest.fixture
def docente(db):
    docente = get_user_model().objects.create_user(
        username="docente", first_name="Laura", last_name="Gómez"
    )
    asignar_rol(docente, Rol.DOCENTE)
    return docente


@pytest.fixture
def bienes(usuario, categoria, categoria_deportes, sala) -> dict[str, Bien]:
    """TEC-00001 a TEC-00003 son portátiles; DEP-00001 es el kit de 10 balones."""
    registrar_entrada(
        usuario=usuario,
        tipo=Entrada.Tipo.COMPRA,
        fecha=timezone.localdate(),
        origen="Proveedor",
        items=[
            ItemEntrada(nombre="Portátil", categoria=categoria, ubicacion=sala, cantidad=3),
            ItemEntrada(
                nombre="Kit fútbol 1", categoria=categoria_deportes, ubicacion=sala, piezas=10
            ),
        ],
    )
    return {b.codigo: b for b in Bien.objects.all()}

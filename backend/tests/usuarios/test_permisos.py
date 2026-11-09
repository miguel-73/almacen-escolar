from datetime import timedelta

import pytest
from django.utils import timezone

from apps.inventario.models import Entrada
from apps.inventario.services import ItemEntrada, registrar_entrada
from apps.prestamos.services import prestar
from apps.usuarios.roles import PREDETERMINADAS, Capacidad, Rol, capacidades_de
from tests.conftest import cliente_de

pytestmark = pytest.mark.django_db


def test_capacidades_por_rol(crear_usuario) -> None:
    docente = crear_usuario("doc", Rol.DOCENTE)
    rectora = crear_usuario("rec", Rol.RECTORIA)
    sin_rol = crear_usuario("nadie")
    admin = crear_usuario("admin", is_staff=True)

    assert capacidades_de(docente) == PREDETERMINADAS[Rol.DOCENTE]
    assert Capacidad.INVENTARIO_EDITAR not in capacidades_de(docente)
    assert Capacidad.USUARIOS_EDITAR in capacidades_de(rectora)
    assert Capacidad.PRESTAMOS_EDITAR not in capacidades_de(rectora)
    assert capacidades_de(sin_rol) == frozenset()
    assert capacidades_de(admin) == frozenset(Capacidad)


@pytest.mark.parametrize(
    ("rol", "metodo", "ruta", "esperado"),
    [
        (Rol.DOCENTE, "get", "/api/inventario/bienes/", 200),
        (Rol.DOCENTE, "post", "/api/inventario/traslados/", 403),
        (Rol.DOCENTE, "post", "/api/prestamos/", 403),
        (Rol.DOCENTE, "post", "/api/inventario/categorias/", 403),
        (Rol.CONTROL_INTERNO, "get", "/api/usuarios/actividad/", 200),
        (Rol.CONTROL_INTERNO, "get", "/api/usuarios/", 403),
        (Rol.RECTORIA, "get", "/api/usuarios/", 200),
        (Rol.RECTORIA, "post", "/api/inventario/entradas/", 403),
        (Rol.ALMACENISTA, "get", "/api/usuarios/actividad/", 403),
        (Rol.DOCENTE, "get", "/api/reportes/", 403),
        (Rol.CONTROL_INTERNO, "get", "/api/reportes/", 200),
        (None, "get", "/api/inventario/bienes/", 403),
    ],
)
def test_cada_rol_solo_hace_lo_suyo(crear_usuario, rol, metodo, ruta, esperado) -> None:
    cliente = cliente_de(crear_usuario("prueba", rol))

    respuesta = getattr(cliente, metodo)(ruta, {}, format="json")

    assert respuesta.status_code in ({esperado} if esperado == 403 else {esperado, 400})


def test_docente_solo_ve_sus_prestamos(crear_usuario, usuario, categoria, sala) -> None:
    laura = crear_usuario("laura", Rol.DOCENTE)
    pedro = crear_usuario("pedro", Rol.DOCENTE)
    registrar_entrada(
        usuario=usuario,
        tipo=Entrada.Tipo.COMPRA,
        fecha=timezone.localdate(),
        origen="X",
        items=[ItemEntrada(nombre="Portátil", categoria=categoria, ubicacion=sala, cantidad=2)],
    )
    comun = {"entregado_por": usuario, "fecha_limite": timezone.now() + timedelta(hours=2)}
    de_laura = prestar(solicitante=laura, codigos=["TEC-00001"], **comun)
    de_pedro = prestar(solicitante=pedro, codigos=["TEC-00002"], **comun)
    cliente = cliente_de(laura)

    lista = cliente.get("/api/prestamos/", {"estado": "", "solicitante": pedro.id}).json()
    ajeno = cliente.get(f"/api/prestamos/{de_pedro.id}/")

    assert [p["id"] for p in lista["results"]] == [de_laura.id]
    assert ajeno.status_code == 404


def test_yo_entrega_rol_y_capacidades(crear_usuario) -> None:
    sin_rol = cliente_de(crear_usuario("nadie"))
    docente = cliente_de(crear_usuario("doc", Rol.DOCENTE, first_name="Ana"))

    assert sin_rol.get("/api/auth/yo/").json()["capacidades"] == []
    datos = docente.get("/api/auth/yo/").json()
    assert (datos["rol"], datos["rol_nombre"], datos["capacidades"]) == (
        "docente",
        "Docente",
        sorted(PREDETERMINADAS[Rol.DOCENTE]),
    )


@pytest.mark.parametrize(
    ("agente", "esperado"),
    [
        (
            "Mozilla/5.0 (iPhone; CPU iPhone OS 18_0 like Mac OS X) AppleWebKit/605.1.15 "
            "(KHTML, like Gecko) Version/18.0 Mobile/15E148 Safari/604.1",
            "iPhone · Safari",
        ),
        (
            "Mozilla/5.0 (iPhone; CPU iPhone OS 18_0 like Mac OS X) AppleWebKit/605.1.15 "
            "(KHTML, like Gecko) CriOS/131.0 Mobile/15E148 Safari/604.1",
            "iPhone · Chrome",
        ),
        (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) "
            "Chrome/131.0 Safari/537.36 Edg/131.0",
            "Windows · Edge",
        ),
        (
            "Mozilla/5.0 (Linux; Android 14; SM-A546E) AppleWebKit/537.36 (KHTML, like Gecko) "
            "Chrome/131.0 Mobile Safari/537.36",
            "Android · Chrome",
        ),
        (
            "Mozilla/5.0 (Macintosh; Intel Mac OS X 14_5) Gecko/20100101 Firefox/132.0",
            "Mac · Firefox",
        ),
        ("", ""),
        ("curl/8.4", "Otro"),
    ],
)
def test_dispositivo_legible(agente, esperado) -> None:
    from apps.usuarios.actividad import dispositivo_de

    assert dispositivo_de(agente) == esperado

"""Roles del colegio y lo que puede hacer cada uno. Es la única fuente: la usan la API y el front.

El rol se guarda como un grupo de Django; lo que puede hacer, en `PermisosRol` (editable en
Usuarios y roles). Un usuario tiene un solo rol. Los cuatro roles base vienen con permisos
predeterminados y no se pueden borrar. El personal administrador y los superusuarios pueden todo.
"""

from dataclasses import dataclass
from enum import StrEnum

from django.contrib.auth.models import AbstractBaseUser, Group


class Rol(StrEnum):
    """Roles base del sistema (siempre existen)."""

    RECTORIA = "rectoria"
    ALMACENISTA = "almacenista"
    DOCENTE = "docente"
    CONTROL_INTERNO = "control_interno"


NOMBRES_ROL: dict[Rol, str] = {
    Rol.RECTORIA: "Rectoría",
    Rol.ALMACENISTA: "Almacenista",
    Rol.DOCENTE: "Docente",
    Rol.CONTROL_INTERNO: "Control interno",
}


class Capacidad(StrEnum):
    """Un permiso: módulo y acción. Editar o eliminar en un módulo incluye consultarlo."""

    INVENTARIO_VER = "inventario.ver"
    INVENTARIO_EDITAR = "inventario.editar"
    INVENTARIO_ELIMINAR = "inventario.eliminar"
    PRESTAMOS_VER = "prestamos.ver"
    PRESTAMOS_VER_TODOS = "prestamos.ver_todos"
    PRESTAMOS_EDITAR = "prestamos.editar"
    ASIGNACIONES_VER = "asignaciones.ver"
    ASIGNACIONES_EDITAR = "asignaciones.editar"
    CONSUMIBLES_VER = "consumibles.ver"
    CONSUMIBLES_EDITAR = "consumibles.editar"
    CONSUMIBLES_ELIMINAR = "consumibles.eliminar"
    MANTENIMIENTOS_VER = "mantenimientos.ver"
    MANTENIMIENTOS_EDITAR = "mantenimientos.editar"
    MANTENIMIENTOS_ELIMINAR = "mantenimientos.eliminar"
    BAJAS_VER = "bajas.ver"
    BAJAS_EDITAR = "bajas.editar"
    REPORTES_VER = "reportes.ver"
    CONFIGURACION_EDITAR = "configuracion.editar"
    USUARIOS_EDITAR = "usuarios.editar"
    ACTIVIDAD_VER = "actividad.ver"


@dataclass(frozen=True)
class Permiso:
    capacidad: Capacidad
    accion: str  # ver | editar | eliminar | extra
    descripcion: str


@dataclass(frozen=True)
class Modulo:
    clave: str
    nombre: str
    permisos: tuple[Permiso, ...]


C = Capacidad

MODULOS: tuple[Modulo, ...] = (
    Modulo(
        "inventario",
        "Inventario",
        (
            Permiso(C.INVENTARIO_VER, "ver", "Bienes, fichas, entradas y tablero"),
            Permiso(C.INVENTARIO_EDITAR, "editar", "Entradas, traslados, fotos y rótulos"),
            Permiso(C.INVENTARIO_ELIMINAR, "eliminar", "Quitar fotos de los bienes"),
        ),
    ),
    Modulo(
        "prestamos",
        "Préstamos",
        (
            Permiso(C.PRESTAMOS_VER, "ver", "Sus propios préstamos"),
            Permiso(C.PRESTAMOS_EDITAR, "editar", "Prestar y recibir devoluciones"),
            Permiso(C.PRESTAMOS_VER_TODOS, "extra", "Ver los préstamos de todos"),
        ),
    ),
    Modulo(
        "asignaciones",
        "Asignaciones",
        (
            Permiso(C.ASIGNACIONES_VER, "ver", "Actas y paz y salvo (propios o de todos)"),
            Permiso(C.ASIGNACIONES_EDITAR, "editar", "Dejar bienes a cargo y recibirlos"),
        ),
    ),
    Modulo(
        "consumibles",
        "Consumibles",
        (
            Permiso(C.CONSUMIBLES_VER, "ver", "Consultar existencias y pedir"),
            Permiso(
                C.CONSUMIBLES_EDITAR, "editar", "Crear artículos, mover existencias, despachar"
            ),
            Permiso(C.CONSUMIBLES_ELIMINAR, "eliminar", "Rechazar solicitudes"),
        ),
    ),
    Modulo(
        "mantenimientos",
        "Mantenimientos",
        (
            Permiso(C.MANTENIMIENTOS_VER, "ver", "Agenda y hoja de vida"),
            Permiso(C.MANTENIMIENTOS_EDITAR, "editar", "Programar, recibir y terminar"),
            Permiso(C.MANTENIMIENTOS_ELIMINAR, "eliminar", "Cancelar mantenimientos"),
        ),
    ),
    Modulo(
        "bajas",
        "Bajas",
        (
            Permiso(C.BAJAS_VER, "ver", "Actas de baja"),
            Permiso(C.BAJAS_EDITAR, "editar", "Dar de baja bienes"),
        ),
    ),
    Modulo("reportes", "Reportes", (Permiso(C.REPORTES_VER, "ver", "Consultar y descargar"),)),
    Modulo(
        "configuracion",
        "Configuración",
        (Permiso(C.CONFIGURACION_EDITAR, "editar", "Colegio, categorías, marcas y ubicaciones"),),
    ),
    Modulo(
        "usuarios",
        "Usuarios y roles",
        (Permiso(C.USUARIOS_EDITAR, "editar", "Crear usuarios y editar roles"),),
    ),
    Modulo("actividad", "Actividad", (Permiso(C.ACTIVIDAD_VER, "ver", "Registro de actividad"),)),
)

# Editar, eliminar o ver todo en un módulo incluye consultarlo.
IMPLICA: dict[Capacidad, Capacidad] = {
    p.capacidad: m.permisos[0].capacidad
    for m in MODULOS
    for p in m.permisos[1:]
    if m.permisos[0].accion == "ver"
}

TODAS = frozenset(Capacidad)
CONSULTAS = frozenset(p.capacidad for m in MODULOS for p in m.permisos if p.accion == "ver")

PREDETERMINADAS: dict[Rol, frozenset[Capacidad]] = {
    Rol.RECTORIA: CONSULTAS | {C.PRESTAMOS_VER_TODOS, C.CONFIGURACION_EDITAR, C.USUARIOS_EDITAR},
    Rol.ALMACENISTA: TODAS - {C.USUARIOS_EDITAR, C.ACTIVIDAD_VER},
    Rol.DOCENTE: CONSULTAS - {C.REPORTES_VER, C.ACTIVIDAD_VER},
    Rol.CONTROL_INTERNO: CONSULTAS | {C.PRESTAMOS_VER_TODOS},
}


def completar(capacidades: set[str] | frozenset[str]) -> frozenset[Capacidad]:
    """Solo las capacidades que existen, con las consultas que implican."""
    validas = {Capacidad(c) for c in capacidades if c in Capacidad._value2member_map_}
    return frozenset(validas | {IMPLICA[c] for c in validas if c in IMPLICA})


def es_administrador(usuario: AbstractBaseUser) -> bool:
    return bool(usuario.is_superuser or usuario.is_staff)


def es_rol(grupo: Group) -> bool:
    return grupo.name in Rol._value2member_map_ or hasattr(grupo, "permisos_rol")


def rol_de(usuario: AbstractBaseUser) -> Group | None:
    """El grupo que hace de rol. Usa la caché de `prefetch_related('groups__permisos_rol')`."""
    for grupo in usuario.groups.all():
        if es_rol(grupo):
            return grupo
    return None


def nombre_rol(grupo: Group) -> str:
    if hasattr(grupo, "permisos_rol"):
        return grupo.permisos_rol.nombre
    return NOMBRES_ROL.get(Rol(grupo.name), grupo.name) if grupo.name in Rol else grupo.name


def capacidades_de_rol(grupo: Group) -> frozenset[Capacidad]:
    if hasattr(grupo, "permisos_rol"):
        return completar(set(grupo.permisos_rol.capacidades))
    if grupo.name in Rol._value2member_map_:
        return PREDETERMINADAS[Rol(grupo.name)]
    return frozenset()


def capacidades_de(usuario: AbstractBaseUser) -> frozenset[Capacidad]:
    if not usuario.is_authenticated or not usuario.is_active:
        return frozenset()
    if es_administrador(usuario):
        return TODAS
    grupo = rol_de(usuario)
    return capacidades_de_rol(grupo) if grupo else frozenset()

from datetime import date

from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.db.models import Count, Q, QuerySet

from .models import RegistroActividad
from .roles import Rol


def usuarios_listar(*, q: str = "", rol: str = "", activo: bool | None = None) -> QuerySet:
    usuarios = (
        get_user_model()
        .objects.select_related("perfil")
        .prefetch_related("groups__permisos_rol")
        .order_by("first_name", "last_name", "username")
    )
    if q:
        usuarios = usuarios.filter(
            Q(username__icontains=q)
            | Q(first_name__icontains=q)
            | Q(last_name__icontains=q)
            | Q(email__icontains=q)
        )
    if rol == "administrador":
        usuarios = usuarios.filter(Q(is_staff=True) | Q(is_superuser=True))
    elif rol:
        usuarios = usuarios.filter(groups__name=rol)
    if activo is not None:
        usuarios = usuarios.filter(is_active=activo)
    return usuarios


def actividad_listar(
    *,
    usuario_id: int | None = None,
    desde: date | None = None,
    hasta: date | None = None,
    solo_rechazadas: bool = False,
    accion: str = "",
) -> QuerySet[RegistroActividad]:
    registros = RegistroActividad.objects.select_related("usuario__perfil")
    if accion:
        registros = registros.filter(descripcion=accion)
    if usuario_id:
        registros = registros.filter(usuario_id=usuario_id)
    if desde:
        registros = registros.filter(fecha__date__gte=desde)
    if hasta:
        registros = registros.filter(fecha__date__lte=hasta)
    if solo_rechazadas:
        registros = registros.filter(codigo_respuesta__gte=400)
    return registros


def roles_listar() -> QuerySet[Group]:
    """Roles base y creados por el colegio, con cuántas personas activas tiene cada uno."""
    return (
        Group.objects.filter(Q(name__in=[r.value for r in Rol]) | Q(permisos_rol__isnull=False))
        .select_related("permisos_rol")
        .annotate(total_usuarios=Count("user", filter=Q(user__is_active=True)))
        .order_by("id")
    )


def acciones_registradas() -> list[str]:
    """Las acciones que aparecen en el registro, para el filtro."""
    return list(
        RegistroActividad.objects.order_by("descripcion")
        .values_list("descripcion", flat=True)
        .distinct()
    )

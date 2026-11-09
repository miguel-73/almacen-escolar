"""Lecturas de préstamos."""

from django.contrib.auth import get_user_model
from django.db.models import Count, Prefetch, Q, QuerySet
from django.utils import timezone

from .models import Prestamo, PrestamoItem

ABIERTOS = "abiertos"
VENCIDOS = "vencidos"
CERRADOS = "cerrados"


def prestamos_listar(*, estado: str = "", solicitante_id: int | None = None) -> QuerySet[Prestamo]:
    prestamos = (
        Prestamo.objects.select_related("solicitante__perfil", "entregado_por")
        .prefetch_related(
            Prefetch("items", queryset=PrestamoItem.objects.select_related("bien", "recibido_por"))
        )
        .annotate(pendientes=Count("items", filter=Q(items__devuelto_en__isnull=True)))
        .order_by("-fecha_prestamo", "-id")
    )
    if solicitante_id:
        prestamos = prestamos.filter(solicitante_id=solicitante_id)
    if estado == ABIERTOS:
        prestamos = prestamos.filter(pendientes__gt=0)
    elif estado == VENCIDOS:
        prestamos = prestamos.filter(pendientes__gt=0, fecha_limite__lt=timezone.now())
    elif estado == CERRADOS:
        prestamos = prestamos.filter(pendientes=0)
    return prestamos


def historial_de_bien(codigo: str) -> QuerySet[PrestamoItem]:
    """Préstamos de un bien, el abierto primero. Lo muestra la ficha que abre el QR."""
    return (
        PrestamoItem.objects.filter(bien__codigo=codigo)
        .select_related("prestamo__solicitante", "recibido_por")
        .order_by("-prestamo__fecha_prestamo")
    )


def resumen_prestamos() -> dict[str, int]:
    abiertos = prestamos_listar(estado=ABIERTOS)
    return {
        "abiertos": abiertos.count(),
        "vencidos": abiertos.filter(fecha_limite__lt=timezone.now()).count(),
        "bienes_prestados": PrestamoItem.objects.filter(devuelto_en__isnull=True).count(),
    }


def solicitantes_listar(q: str = "") -> QuerySet:
    # ponytail: filtrar por rol docente cuando exista el módulo de usuarios y roles.
    usuarios = (
        get_user_model()
        .objects.filter(is_active=True)
        .select_related("perfil")
        .order_by("first_name", "username")
    )
    if q:
        usuarios = usuarios.filter(
            Q(first_name__icontains=q) | Q(last_name__icontains=q) | Q(username__icontains=q)
        )
    return usuarios

"""Lecturas de asignaciones."""

from typing import Any

from django.db.models import Count, Q, QuerySet

from .models import Asignacion, AsignacionItem

VIGENTES = "vigentes"
CERRADAS = "cerradas"


def asignaciones_listar(*, estado: str = "", persona_id: int | None = None) -> QuerySet[Asignacion]:
    asignaciones = (
        Asignacion.objects.select_related("persona__perfil", "entregado_por")
        .prefetch_related("items__bien__categoria", "items__bien__ubicacion__sede")
        .annotate(
            total_bienes=Count("items", distinct=True),
            pendientes=Count("items", filter=Q(items__devuelto_en__isnull=True), distinct=True),
        )
        .order_by("-fecha", "-id")
    )
    if persona_id:
        asignaciones = asignaciones.filter(persona_id=persona_id)
    if estado == VIGENTES:
        asignaciones = asignaciones.filter(pendientes__gt=0)
    elif estado == CERRADAS:
        asignaciones = asignaciones.filter(pendientes=0)
    return asignaciones


def resumen_asignaciones() -> dict[str, Any]:
    vigentes = AsignacionItem.objects.filter(devuelto_en__isnull=True)
    return {
        "bienes_a_cargo": vigentes.count(),
        "personas": vigentes.values("asignacion__persona").distinct().count(),
        "actas_vigentes": asignaciones_listar(estado=VIGENTES).count(),
    }

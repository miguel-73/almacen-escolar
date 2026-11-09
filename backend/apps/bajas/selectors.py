"""Lecturas de bajas."""

from datetime import date
from typing import Any

from django.db.models import Count, QuerySet, Sum
from django.utils import timezone

from .models import Baja


def bajas_listar(
    *, desde: date | None = None, hasta: date | None = None, motivo: str = ""
) -> QuerySet[Baja]:
    bajas = (
        Baja.objects.select_related("registrada_por")
        .annotate(total_bienes=Count("items"), valor=Sum("items__valor"))
        .order_by("-fecha", "-id")
    )
    if desde:
        bajas = bajas.filter(fecha__gte=desde)
    if hasta:
        bajas = bajas.filter(fecha__lte=hasta)
    if motivo:
        bajas = bajas.filter(motivo=motivo)
    return bajas


def resumen_bajas() -> dict[str, Any]:
    """Lo retirado en el año en curso."""
    del_anio = Baja.objects.filter(fecha__year=timezone.localdate().year)
    totales = del_anio.aggregate(bienes=Count("items"), valor=Sum("items__valor"))
    return {"actas": del_anio.count(), "bienes": totales["bienes"], "valor": totales["valor"] or 0}


def detalle_qs() -> QuerySet[Baja]:
    return bajas_listar().prefetch_related("items__bien__categoria", "items__bien__ubicacion__sede")

"""Lecturas del inventario."""

from decimal import Decimal
from typing import Any

from django.db.models import Count, Q, QuerySet, Sum

from .models import Bien, Entrada, Movimiento


def bienes_listar(
    *,
    q: str = "",
    categoria_id: int | None = None,
    ubicacion_id: int | None = None,
    sede_id: int | None = None,
    estado: str = "",
    incluir_inactivos: bool = False,
) -> QuerySet[Bien]:
    bienes = Bien.objects.select_related("categoria", "marca", "ubicacion__sede", "responsable")
    if not incluir_inactivos:
        bienes = bienes.filter(activo=True)
    if q:
        bienes = bienes.filter(
            Q(codigo__icontains=q)
            | Q(nombre__icontains=q)
            | Q(serial__icontains=q)
            | Q(modelo__icontains=q)
        )
    if categoria_id:
        bienes = bienes.filter(categoria_id=categoria_id)
    if ubicacion_id:
        bienes = bienes.filter(ubicacion_id=ubicacion_id)
    if sede_id:
        bienes = bienes.filter(ubicacion__sede_id=sede_id)
    if estado:
        bienes = bienes.filter(estado=estado)
    return bienes


def bien_detalle_qs() -> QuerySet[Bien]:
    return Bien.objects.select_related(
        "categoria", "marca", "ubicacion__sede", "responsable", "entrada", "baja_item__baja"
    )


def movimientos_de_bien(bien: Bien) -> QuerySet[Movimiento]:
    return bien.movimientos.select_related(
        "ubicacion_origen__sede", "ubicacion_destino__sede", "usuario"
    )


def entradas_listar() -> QuerySet[Entrada]:
    # El orden va explícito: Django no aplica Meta.ordering a consultas con GROUP BY (el Count).
    return (
        Entrada.objects.select_related("registrada_por")
        .annotate(total_bienes=Count("bienes"))
        .order_by("-fecha", "-id")
    )


def resumen_inventario() -> dict[str, Any]:
    """Indicadores del tablero de inicio."""
    activos = Bien.objects.filter(activo=True)
    totales = activos.aggregate(total=Count("id"), valor=Sum("valor"))
    return {
        "total_bienes": totales["total"],
        "valor_total": totales["valor"] or Decimal("0"),
        "por_estado": list(activos.values("estado").annotate(total=Count("id")).order_by("estado")),
        "por_categoria": list(
            activos.values("categoria__nombre").annotate(total=Count("id")).order_by("-total")
        ),
        "por_sede": list(
            activos.values("ubicacion__sede__nombre").annotate(total=Count("id")).order_by("-total")
        ),
        "ultimas_entradas": list(
            entradas_listar().values("id", "tipo", "fecha", "origen", "total_bienes")[:5]
        ),
    }


def bienes_para_rotulos(
    *,
    codigos: list[str] | None = None,
    entrada_id: int | None = None,
    ubicacion_id: int | None = None,
) -> list[Bien]:
    bienes = Bien.objects.filter(activo=True).select_related("ubicacion__sede").order_by("codigo")
    if codigos:
        bienes = bienes.filter(codigo__in=codigos)
    if entrada_id:
        bienes = bienes.filter(entrada_id=entrada_id)
    if ubicacion_id:
        bienes = bienes.filter(ubicacion_id=ubicacion_id)
    return list(bienes)

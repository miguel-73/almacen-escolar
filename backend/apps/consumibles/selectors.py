"""Lecturas de consumibles."""

from typing import Any

from django.db.models import Case, CharField, Count, F, Q, QuerySet, Value, When

from .models import Consumible, MovimientoConsumible, Solicitud

AGOTADO = "agotado"
BAJO = "bajo"
EN_MINIMO = "en_minimo"
SUFICIENTE = "suficiente"
POR_PEDIR = "por_pedir"

NOMBRES_ESTADO = {
    AGOTADO: "Agotado",
    BAJO: "Bajo el mínimo",
    EN_MINIMO: "En el mínimo",
    SUFICIENTE: "Suficiente",
}


def _con_estado(consumibles: QuerySet[Consumible]) -> QuerySet[Consumible]:
    return consumibles.annotate(
        estado_stock=Case(
            When(existencia=0, then=Value(AGOTADO)),
            When(existencia__lt=F("minimo"), then=Value(BAJO)),
            When(existencia=F("minimo"), then=Value(EN_MINIMO)),
            default=Value(SUFICIENTE),
            output_field=CharField(),
        )
    )


def consumibles_listar(
    *,
    q: str = "",
    grupo: str = "",
    ubicacion_id: int | None = None,
    estado: str = "",
    incluir_inactivos: bool = False,
) -> QuerySet[Consumible]:
    consumibles = _con_estado(Consumible.objects.select_related("ubicacion__sede"))
    if not incluir_inactivos:
        consumibles = consumibles.filter(activo=True)
    for palabra in q.split():
        consumibles = consumibles.filter(
            Q(nombre__icontains=palabra) | Q(unidad__icontains=palabra)
        )
    if grupo:
        consumibles = consumibles.filter(grupo=grupo)
    if ubicacion_id:
        consumibles = consumibles.filter(ubicacion_id=ubicacion_id)
    if estado == POR_PEDIR:
        consumibles = consumibles.filter(existencia__lte=F("minimo"))
    elif estado:
        consumibles = consumibles.filter(estado_stock=estado)
    return consumibles.order_by("nombre", "id")


def resumen_consumibles(*, solicitante_id: int | None = None) -> dict[str, Any]:
    activos = Consumible.objects.filter(activo=True)
    totales = activos.aggregate(
        total=Count("id"),
        por_pedir=Count("id", filter=Q(existencia__lte=F("minimo"))),
        agotados=Count("id", filter=Q(existencia=0)),
    )
    pendientes = Solicitud.objects.filter(estado=Solicitud.Estado.PENDIENTE)
    if solicitante_id:
        pendientes = pendientes.filter(solicitante_id=solicitante_id)
    return {**totales, "solicitudes_pendientes": pendientes.count()}


def movimientos_de(consumible: Consumible) -> QuerySet[MovimientoConsumible]:
    return consumible.movimientos.select_related("usuario", "receptor").order_by("-fecha", "-id")


def solicitudes_listar(
    *, estado: str = "", solicitante_id: int | None = None
) -> QuerySet[Solicitud]:
    solicitudes = Solicitud.objects.select_related(
        "solicitante__perfil", "atendida_por"
    ).prefetch_related("items__consumible")
    if estado:
        solicitudes = solicitudes.filter(estado=estado)
    if solicitante_id:
        solicitudes = solicitudes.filter(solicitante_id=solicitante_id)
    return solicitudes.order_by("-creada", "-id")

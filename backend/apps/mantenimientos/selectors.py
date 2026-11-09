"""Lecturas de mantenimientos."""

from typing import Any

from django.db.models import Q, QuerySet, Sum
from django.utils import timezone

from .models import Mantenimiento

E = Mantenimiento.Estado
ATRASADOS = "atrasados"


def mantenimientos_listar(
    *, estado: str = "", bien_codigo: str = "", tipo: str = "", q: str = ""
) -> QuerySet[Mantenimiento]:
    mantenimientos = Mantenimiento.objects.select_related(
        "bien__categoria", "bien__ubicacion__sede", "registrado_por"
    )
    if estado == ATRASADOS:
        mantenimientos = mantenimientos.filter(
            estado=E.PROGRAMADO, fecha_programada__lt=timezone.localdate()
        )
    elif estado:
        mantenimientos = mantenimientos.filter(estado=estado)
    if bien_codigo:
        mantenimientos = mantenimientos.filter(bien__codigo=bien_codigo.upper())
    if tipo:
        mantenimientos = mantenimientos.filter(tipo=tipo)
    for palabra in q.split():
        mantenimientos = mantenimientos.filter(
            Q(bien__codigo__icontains=palabra)
            | Q(bien__nombre__icontains=palabra)
            | Q(descripcion__icontains=palabra)
            | Q(tecnico__icontains=palabra)
        )
    # Lo abierto por fecha (lo más urgente primero); lo cerrado, lo más reciente primero.
    if estado in {E.TERMINADO, E.CANCELADO}:
        return mantenimientos.order_by("-terminado_en", "-fecha_programada", "-id")
    return mantenimientos.order_by("fecha_programada", "id")


def resumen_mantenimientos() -> dict[str, Any]:
    hoy = timezone.localdate()
    abiertos = Mantenimiento.objects.filter(estado=E.PROGRAMADO)
    del_anio = Mantenimiento.objects.filter(estado=E.TERMINADO, terminado_en__year=hoy.year)
    return {
        "programados": abiertos.count(),
        "atrasados": abiertos.filter(fecha_programada__lt=hoy).count(),
        "en_curso": Mantenimiento.objects.filter(estado=E.EN_CURSO).count(),
        "terminados_anio": del_anio.count(),
        "costo_anio": del_anio.aggregate(total=Sum("costo"))["total"] or 0,
    }

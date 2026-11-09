"""Casos de uso de mantenimientos: programar, iniciar, terminar y cancelar."""

import calendar
from datetime import date
from decimal import Decimal

from django.contrib.auth.models import AbstractBaseUser
from django.db import transaction
from django.utils import timezone

from apps.core.exceptions import ReglaDeNegocio
from apps.inventario.models import Bien, Movimiento
from apps.inventario.services import CambioBien, registrar_movimientos
from apps.prestamos.models import PrestamoItem

from .models import Mantenimiento

E = Mantenimiento.Estado


def sumar_meses(fecha: date, meses: int) -> date:
    """La misma fecha N meses después (el 31 pasa al último día del mes si no existe)."""
    mes = fecha.month - 1 + meses
    anio, mes = fecha.year + mes // 12, mes % 12 + 1
    return date(anio, mes, min(fecha.day, calendar.monthrange(anio, mes)[1]))


def en_mantenimiento(bien: Bien) -> bool:
    return Mantenimiento.objects.filter(bien=bien, estado=E.EN_CURSO).exists()


@transaction.atomic
def programar(
    *,
    bien: Bien,
    tipo: str,
    fecha_programada: date,
    descripcion: str,
    usuario: AbstractBaseUser,
    tecnico: str = "",
    cada_meses: int | None = None,
) -> Mantenimiento:
    if not bien.activo:
        raise ReglaDeNegocio(f"{bien.codigo} está dado de baja.", "bien")
    if not descripcion.strip():
        raise ReglaDeNegocio("Describa qué hay que hacer o qué falla.", "descripcion")
    if cada_meses is not None and not 1 <= cada_meses <= 60:
        raise ReglaDeNegocio("La repetición va de 1 a 60 meses.", "cada_meses")
    if tipo == Mantenimiento.Tipo.CORRECTIVO and cada_meses:
        raise ReglaDeNegocio("Solo los preventivos se repiten.", "cada_meses")
    return Mantenimiento.objects.create(
        bien=bien,
        tipo=tipo,
        fecha_programada=fecha_programada,
        descripcion=descripcion.strip(),
        tecnico=tecnico.strip(),
        cada_meses=cada_meses or None,
        registrado_por=usuario,
    )


def _bloqueado(mantenimiento_id: int, estados: set[str]) -> Mantenimiento:
    m = Mantenimiento.objects.select_for_update().select_related("bien").get(pk=mantenimiento_id)
    if m.estado not in estados:
        raise ReglaDeNegocio(f"El mantenimiento ya está {m.get_estado_display().lower()}.")
    return m


@transaction.atomic
def iniciar(*, mantenimiento: Mantenimiento, usuario: AbstractBaseUser) -> Mantenimiento:
    """El equipo entra a mantenimiento: desde ahora no se presta ni se asigna."""
    m = _bloqueado(mantenimiento.pk, {E.PROGRAMADO})
    if PrestamoItem.objects.filter(bien=m.bien, devuelto_en__isnull=True).exists():
        raise ReglaDeNegocio(f"{m.bien.codigo} está prestado; reciba primero la devolución.")
    if en_mantenimiento(m.bien):
        raise ReglaDeNegocio(f"{m.bien.codigo} ya tiene un mantenimiento en curso.")
    m.estado = E.EN_CURSO
    m.iniciado_en = timezone.now()
    m.save(update_fields=["estado", "iniciado_en"])
    registrar_movimientos(
        cambios=[CambioBien(m.bien, m.bien.estado)],
        tipo=Movimiento.Tipo.MANTENIMIENTO,
        usuario=usuario,
        detalle=f"Entra a mantenimiento {m.get_tipo_display().lower()}: {m.descripcion}"[:255],
    )
    return m


@transaction.atomic
def terminar(
    *,
    mantenimiento: Mantenimiento,
    usuario: AbstractBaseUser,
    resultado: str,
    estado_final: str,
    costo: Decimal = Decimal("0"),
) -> Mantenimiento:
    """Cierra con el estado en que queda el equipo; si se repite, agenda el siguiente."""
    m = _bloqueado(mantenimiento.pk, {E.EN_CURSO})
    if not resultado.strip():
        raise ReglaDeNegocio("Cuente qué se hizo y cómo quedó.", "resultado")
    if costo < 0:
        raise ReglaDeNegocio("El costo no puede ser negativo.", "costo")
    m.estado = E.TERMINADO
    m.terminado_en = timezone.now()
    m.resultado = resultado.strip()
    m.costo = costo
    m.estado_final = estado_final
    m.save(update_fields=["estado", "terminado_en", "resultado", "costo", "estado_final"])
    registrar_movimientos(
        cambios=[CambioBien(m.bien, estado_final)],
        tipo=Movimiento.Tipo.MANTENIMIENTO,
        usuario=usuario,
        detalle=f"Sale de mantenimiento: {m.resultado}"[:255],
    )
    if m.cada_meses:
        Mantenimiento.objects.create(
            bien=m.bien,
            tipo=m.tipo,
            fecha_programada=sumar_meses(timezone.localdate(), m.cada_meses),
            descripcion=m.descripcion,
            tecnico=m.tecnico,
            cada_meses=m.cada_meses,
            registrado_por=usuario,
        )
    return m


@transaction.atomic
def cancelar(*, mantenimiento: Mantenimiento, motivo: str) -> Mantenimiento:
    if not motivo.strip():
        raise ReglaDeNegocio("Escriba por qué se cancela.", "motivo")
    m = _bloqueado(mantenimiento.pk, {E.PROGRAMADO})
    m.estado = E.CANCELADO
    m.resultado = motivo.strip()
    m.save(update_fields=["estado", "resultado"])
    return m

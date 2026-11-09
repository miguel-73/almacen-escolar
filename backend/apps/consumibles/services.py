"""Casos de uso de consumibles: entradas, salidas, ajustes y solicitudes."""

from dataclasses import dataclass

from django.contrib.auth.models import AbstractBaseUser
from django.db import transaction
from django.utils import timezone

from apps.core.exceptions import ReglaDeNegocio

from .models import Consumible, MovimientoConsumible, Solicitud, SolicitudItem

T = MovimientoConsumible.Tipo


@transaction.atomic
def registrar_movimiento(
    *,
    consumible: Consumible,
    tipo: str,
    cantidad: int,
    usuario: AbstractBaseUser,
    detalle: str = "",
    receptor: AbstractBaseUser | None = None,
    solicitud: Solicitud | None = None,
) -> MovimientoConsumible:
    """Entrada suma, salida resta y ajuste deja la existencia en `cantidad` (lo contado)."""
    bloqueado = Consumible.objects.select_for_update().get(pk=consumible.pk)
    if tipo == T.AJUSTE:
        if cantidad < 0:
            raise ReglaDeNegocio("El conteo no puede ser negativo.", "cantidad")
        if not detalle.strip():
            raise ReglaDeNegocio(
                "Explique el ajuste (por ejemplo: conteo de fin de mes).", "detalle"
            )
        cambio = cantidad - bloqueado.existencia
    else:
        if cantidad <= 0:
            raise ReglaDeNegocio("La cantidad debe ser mayor que cero.", "cantidad")
        cambio = cantidad if tipo == T.ENTRADA else -cantidad
    nueva = bloqueado.existencia + cambio
    if nueva < 0:
        raise ReglaDeNegocio(
            f"Solo hay {bloqueado.existencia} {bloqueado.unidad.lower()} de {bloqueado.nombre}.",
            "cantidad",
        )
    if not bloqueado.activo:
        raise ReglaDeNegocio(f"{bloqueado.nombre} está inactivo.", "consumible")
    bloqueado.existencia = nueva
    bloqueado.save(update_fields=["existencia"])
    consumible.existencia = nueva
    return MovimientoConsumible.objects.create(
        consumible=bloqueado,
        tipo=tipo,
        cantidad=cambio,
        existencia=nueva,
        usuario=usuario,
        receptor=receptor,
        solicitud=solicitud,
        detalle=detalle.strip(),
    )


@transaction.atomic
def crear_consumible(
    *, datos: dict, existencia_inicial: int, usuario: AbstractBaseUser
) -> Consumible:
    """Crea el consumible; si ya hay existencias, entran al kardex como primera entrada."""
    consumible = Consumible.objects.create(**datos)
    if existencia_inicial:
        registrar_movimiento(
            consumible=consumible,
            tipo=T.ENTRADA,
            cantidad=existencia_inicial,
            usuario=usuario,
            detalle="Existencia inicial",
        )
    return consumible


@dataclass(frozen=True)
class Pedido:
    consumible: Consumible
    cantidad: int


@transaction.atomic
def solicitar(
    *, solicitante: AbstractBaseUser, pedidos: list[Pedido], observaciones: str = ""
) -> Solicitud:
    if not pedidos:
        raise ReglaDeNegocio("Agregue al menos un consumible.", "items")
    vistos: set[int] = set()
    for p in pedidos:
        if p.consumible.pk in vistos:
            raise ReglaDeNegocio(f"{p.consumible.nombre} está repetido.", "items")
        vistos.add(p.consumible.pk)
        if p.cantidad <= 0:
            raise ReglaDeNegocio("Las cantidades deben ser mayores que cero.", "items")
        if not p.consumible.activo:
            raise ReglaDeNegocio(f"{p.consumible.nombre} ya no se maneja.", "items")
    solicitud = Solicitud.objects.create(
        solicitante=solicitante, observaciones=observaciones.strip()
    )
    SolicitudItem.objects.bulk_create(
        SolicitudItem(solicitud=solicitud, consumible=p.consumible, cantidad=p.cantidad)
        for p in pedidos
    )
    return solicitud


def _pendiente(solicitud_id: int) -> Solicitud:
    solicitud = Solicitud.objects.select_for_update().get(pk=solicitud_id)
    if solicitud.estado != Solicitud.Estado.PENDIENTE:
        raise ReglaDeNegocio(f"La solicitud ya está {solicitud.get_estado_display().lower()}.")
    return solicitud


@transaction.atomic
def despachar(
    *, solicitud: Solicitud, usuario: AbstractBaseUser, entregas: dict[int, int], nota: str = ""
) -> Solicitud:
    """Entrega lo pedido (o menos, si no alcanza). `entregas` va de id de renglón a cantidad."""
    solicitud = _pendiente(solicitud.pk)
    items = list(solicitud.items.select_related("consumible").order_by("id"))
    ajenos = set(entregas) - {i.id for i in items}
    if ajenos:
        raise ReglaDeNegocio("Hay renglones que no son de esta solicitud.", "entregas")
    if not any(entregas.get(i.id, 0) for i in items):
        raise ReglaDeNegocio("Entregue al menos un consumible o rechace la solicitud.", "entregas")
    for item in items:
        cantidad = entregas.get(item.id, 0)
        if cantidad < 0 or cantidad > item.cantidad:
            raise ReglaDeNegocio(
                f"De {item.consumible.nombre} se pidieron {item.cantidad}.", "entregas"
            )
        item.entregada = cantidad
        item.save(update_fields=["entregada"])
        if cantidad:
            registrar_movimiento(
                consumible=item.consumible,
                tipo=T.SALIDA,
                cantidad=cantidad,
                usuario=usuario,
                receptor=solicitud.solicitante,
                solicitud=solicitud,
                detalle=f"Solicitud {solicitud.id}",
            )
    solicitud.estado = Solicitud.Estado.DESPACHADA
    solicitud.atendida_por = usuario
    solicitud.atendida_en = timezone.now()
    solicitud.respuesta = nota.strip()
    solicitud.save(update_fields=["estado", "atendida_por", "atendida_en", "respuesta"])
    return solicitud


@transaction.atomic
def rechazar(*, solicitud: Solicitud, usuario: AbstractBaseUser, motivo: str) -> Solicitud:
    if not motivo.strip():
        raise ReglaDeNegocio("Escriba el motivo del rechazo.", "motivo")
    solicitud = _pendiente(solicitud.pk)
    solicitud.estado = Solicitud.Estado.RECHAZADA
    solicitud.atendida_por = usuario
    solicitud.atendida_en = timezone.now()
    solicitud.respuesta = motivo.strip()
    solicitud.save(update_fields=["estado", "atendida_por", "atendida_en", "respuesta"])
    return solicitud

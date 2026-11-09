"""Casos de uso de préstamos: prestar y recibir la devolución."""

from dataclasses import dataclass
from datetime import datetime

from django.contrib.auth.models import AbstractBaseUser
from django.db import transaction
from django.utils import timezone

from apps.core.exceptions import ReglaDeNegocio
from apps.inventario.models import Bien, Movimiento
from apps.inventario.services import CambioBien, registrar_movimientos
from apps.mantenimientos.models import Mantenimiento

from .models import Prestamo, PrestamoItem

MAX_BIENES_POR_PRESTAMO = 200
GRAVEDAD = {Bien.Estado.BUENO: 0, Bien.Estado.REGULAR: 1, Bien.Estado.DANADO: 2}


@dataclass(frozen=True)
class Devolucion:
    codigo: str
    estado: str
    piezas: int
    novedad: str = ""


def _nombre(usuario: AbstractBaseUser) -> str:
    return usuario.get_full_name() or usuario.get_username()


def _lista(codigos: set[str] | list[str]) -> str:
    return ", ".join(sorted(codigos))


@transaction.atomic
def prestar(
    *,
    solicitante: AbstractBaseUser,
    entregado_por: AbstractBaseUser,
    fecha_limite: datetime,
    codigos: list[str],
    observaciones: str = "",
) -> Prestamo:
    """Presta uno o varios bienes (un kit cuenta como un bien) hasta la fecha límite."""
    if not codigos:
        raise ReglaDeNegocio("Escanee o escriba al menos un código.", "codigos")
    if len(codigos) > MAX_BIENES_POR_PRESTAMO:
        raise ReglaDeNegocio(f"Máximo {MAX_BIENES_POR_PRESTAMO} bienes por préstamo.", "codigos")
    repetidos = {c for c in codigos if codigos.count(c) > 1}
    if repetidos:
        raise ReglaDeNegocio(f"Códigos repetidos: {_lista(repetidos)}.", "codigos")
    if fecha_limite <= timezone.now():
        raise ReglaDeNegocio("La fecha de devolución debe ser posterior a ahora.", "fecha_limite")
    if not solicitante.is_active:
        raise ReglaDeNegocio("La persona está inactiva.", "solicitante")

    bienes = list(
        Bien.objects.select_for_update(of=("self",))
        .select_related("ubicacion")
        .filter(codigo__in=codigos, activo=True)
        .order_by("codigo")
    )
    faltan = set(codigos) - {b.codigo for b in bienes}
    if faltan:
        raise ReglaDeNegocio(f"No existen o están dados de baja: {_lista(faltan)}.", "codigos")
    danados = {b.codigo for b in bienes if b.estado == Bien.Estado.DANADO}
    if danados:
        raise ReglaDeNegocio(f"No se prestan bienes dañados: {_lista(danados)}.", "codigos")
    en_taller = set(
        Mantenimiento.objects.filter(
            bien__in=bienes, estado=Mantenimiento.Estado.EN_CURSO
        ).values_list("bien__codigo", flat=True)
    )
    if en_taller:
        raise ReglaDeNegocio(f"Están en mantenimiento: {_lista(en_taller)}.", "codigos")
    prestados = set(
        PrestamoItem.objects.filter(bien__in=bienes, devuelto_en__isnull=True).values_list(
            "bien__codigo", flat=True
        )
    )
    if prestados:
        raise ReglaDeNegocio(f"Ya están prestados: {_lista(prestados)}.", "codigos")

    prestamo = Prestamo.objects.create(
        solicitante=solicitante,
        entregado_por=entregado_por,
        fecha_limite=fecha_limite,
        observaciones=observaciones,
    )
    PrestamoItem.objects.bulk_create(
        PrestamoItem(prestamo=prestamo, bien=b, piezas_entregadas=b.piezas, estado_entrega=b.estado)
        for b in bienes
    )
    limite = timezone.localtime(fecha_limite)
    registrar_movimientos(
        cambios=[CambioBien(b, b.estado) for b in bienes],
        tipo=Movimiento.Tipo.PRESTAMO,
        usuario=entregado_por,
        detalle=f"Préstamo {prestamo.id} a {_nombre(solicitante)} hasta {limite:%Y-%m-%d %H:%M}",
    )
    return prestamo


@transaction.atomic
def devolver(
    *, prestamo: Prestamo, recibido_por: AbstractBaseUser, devoluciones: list[Devolucion]
) -> Prestamo:
    """Recibe todos o parte de los bienes, con el estado y las piezas que llegan.

    Si llegan menos piezas o en peor estado que al prestar, la novedad es obligatoria.
    """
    if not devoluciones:
        raise ReglaDeNegocio("Indique al menos un bien devuelto.", "items")
    pendientes = {
        item.bien.codigo: item
        for item in prestamo.items.select_for_update(of=("self",))
        .select_related("bien__ubicacion")
        .filter(devuelto_en__isnull=True)
    }
    ajenos = {d.codigo for d in devoluciones} - pendientes.keys()
    if ajenos:
        raise ReglaDeNegocio(f"No están pendientes en este préstamo: {_lista(ajenos)}.", "items")

    ahora = timezone.now()
    cambios: list[CambioBien] = []
    novedades: list[str] = []
    for d in devoluciones:
        item = pendientes[d.codigo]
        if not 0 <= d.piezas <= item.piezas_entregadas:
            raise ReglaDeNegocio(
                f"{d.codigo}: las piezas devueltas van de 0 a {item.piezas_entregadas}.", "items"
            )
        empeoro = GRAVEDAD[d.estado] > GRAVEDAD[item.estado_entrega]
        faltan = item.piezas_entregadas - d.piezas
        if (empeoro or faltan) and not d.novedad.strip():
            raise ReglaDeNegocio(f"{d.codigo}: explique la novedad.", "items")
        item.devuelto_en = ahora
        item.recibido_por = recibido_por
        item.piezas_devueltas = d.piezas
        item.estado_devolucion = d.estado
        item.novedad = d.novedad.strip()
        cambios.append(CambioBien(item.bien, d.estado, d.piezas))
        if item.novedad:
            falta = f" (faltan {faltan})" if faltan else ""
            novedades.append(f"{d.codigo}{falta}: {item.novedad}")

    PrestamoItem.objects.bulk_update(
        [pendientes[d.codigo] for d in devoluciones],
        ["devuelto_en", "recibido_por", "piezas_devueltas", "estado_devolucion", "novedad"],
    )
    detalle = f"Devolución préstamo {prestamo.id}"
    if novedades:
        detalle += ". " + "; ".join(novedades)
    registrar_movimientos(
        cambios=cambios, tipo=Movimiento.Tipo.DEVOLUCION, usuario=recibido_por, detalle=detalle
    )
    return prestamo

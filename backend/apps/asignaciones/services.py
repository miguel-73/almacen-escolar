"""Casos de uso de asignaciones: entregar bienes a cargo y recibirlos de vuelta."""

from dataclasses import dataclass
from datetime import date

from django.contrib.auth.models import AbstractBaseUser
from django.db import transaction
from django.utils import timezone

from apps.core.exceptions import ReglaDeNegocio
from apps.inventario.models import Bien, Movimiento
from apps.inventario.services import CambioBien, registrar_movimientos
from apps.mantenimientos.models import Mantenimiento
from apps.prestamos.models import PrestamoItem

from .models import Asignacion, AsignacionItem

GRAVEDAD = {Bien.Estado.BUENO: 0, Bien.Estado.REGULAR: 1, Bien.Estado.DANADO: 2}
MAX_BIENES = 500


def _nombre(usuario: AbstractBaseUser) -> str:
    return usuario.get_full_name() or usuario.get_username()


def _lista(codigos: set[str]) -> str:
    return ", ".join(sorted(codigos))


@transaction.atomic
def asignar(
    *,
    persona: AbstractBaseUser,
    codigos: list[str],
    usuario: AbstractBaseUser,
    fecha: date | None = None,
    observaciones: str = "",
) -> Asignacion:
    """Deja los bienes a cargo de la persona hasta que los devuelva."""
    fecha = fecha or timezone.localdate()
    if not codigos:
        raise ReglaDeNegocio("Escanee o escriba al menos un código.", "codigos")
    if len(codigos) > MAX_BIENES:
        raise ReglaDeNegocio(f"Máximo {MAX_BIENES} bienes por acta.", "codigos")
    repetidos = {c for c in codigos if codigos.count(c) > 1}
    if repetidos:
        raise ReglaDeNegocio(f"Códigos repetidos: {_lista(repetidos)}.", "codigos")
    if fecha > timezone.localdate():
        raise ReglaDeNegocio("La fecha no puede ser futura.", "fecha")
    if not persona.is_active:
        raise ReglaDeNegocio("La persona está inactiva.", "persona")

    bienes = list(
        Bien.objects.select_for_update(of=("self",))
        .select_related("ubicacion")
        .filter(codigo__in=codigos)
        .order_by("codigo")
    )
    faltan = set(codigos) - {b.codigo for b in bienes}
    if faltan:
        raise ReglaDeNegocio(f"No existen: {_lista(faltan)}.", "codigos")
    retirados = {b.codigo for b in bienes if not b.activo}
    if retirados:
        raise ReglaDeNegocio(f"Están dados de baja: {_lista(retirados)}.", "codigos")
    asignados = dict(
        AsignacionItem.objects.filter(bien__in=bienes, devuelto_en__isnull=True).values_list(
            "bien__codigo", "asignacion__persona__username"
        )
    )
    if asignados:
        raise ReglaDeNegocio(
            f"Ya están asignados (primero reciba la devolución): {_lista(set(asignados))}.",
            "codigos",
        )
    prestados = set(
        PrestamoItem.objects.filter(bien__in=bienes, devuelto_en__isnull=True).values_list(
            "bien__codigo", flat=True
        )
    )
    if prestados:
        raise ReglaDeNegocio(f"Están prestados: {_lista(prestados)}.", "codigos")
    en_taller = set(
        Mantenimiento.objects.filter(
            bien__in=bienes, estado=Mantenimiento.Estado.EN_CURSO
        ).values_list("bien__codigo", flat=True)
    )
    if en_taller:
        raise ReglaDeNegocio(f"Están en mantenimiento: {_lista(en_taller)}.", "codigos")

    asignacion = Asignacion.objects.create(
        persona=persona, fecha=fecha, entregado_por=usuario, observaciones=observaciones.strip()
    )
    AsignacionItem.objects.bulk_create(
        AsignacionItem(asignacion=asignacion, bien=b, estado_entrega=b.estado) for b in bienes
    )
    Bien.objects.filter(pk__in=[b.pk for b in bienes]).update(responsable=persona)
    registrar_movimientos(
        cambios=[CambioBien(b, b.estado) for b in bienes],
        tipo=Movimiento.Tipo.ASIGNACION,
        usuario=usuario,
        detalle=f"{asignacion.numero} a cargo de {_nombre(persona)}",
    )
    return asignacion


@dataclass(frozen=True)
class Recibido:
    codigo: str
    estado: str
    novedad: str = ""


@transaction.atomic
def recibir(
    *, asignacion: Asignacion, recibido_por: AbstractBaseUser, recibidos: list[Recibido]
) -> Asignacion:
    """Recibe bienes que la persona tenía a cargo (todos o parte).

    Si llegan en peor estado que como se entregaron, la novedad es obligatoria.
    """
    if not recibidos:
        raise ReglaDeNegocio("Indique al menos un bien que se recibe.", "items")
    pendientes = {
        item.bien.codigo: item
        for item in asignacion.items.select_for_update(of=("self",))
        .select_related("bien__ubicacion")
        .filter(devuelto_en__isnull=True)
    }
    ajenos = {r.codigo for r in recibidos} - pendientes.keys()
    if ajenos:
        raise ReglaDeNegocio(f"No están pendientes en esta acta: {_lista(ajenos)}.", "items")
    ahora = timezone.now()
    cambios: list[CambioBien] = []
    for r in recibidos:
        item = pendientes[r.codigo]
        if GRAVEDAD[r.estado] > GRAVEDAD[item.estado_entrega] and not r.novedad.strip():
            raise ReglaDeNegocio(f"{r.codigo}: llegó en peor estado, explique qué pasó.", "items")
        item.devuelto_en = ahora
        item.estado_devolucion = r.estado
        item.recibido_por = recibido_por
        item.novedad = r.novedad.strip()
        cambios.append(CambioBien(item.bien, r.estado))
    AsignacionItem.objects.bulk_update(
        [pendientes[r.codigo] for r in recibidos],
        ["devuelto_en", "estado_devolucion", "recibido_por", "novedad"],
    )
    Bien.objects.filter(pk__in=[c.bien.pk for c in cambios]).update(responsable=None)
    registrar_movimientos(
        cambios=cambios,
        tipo=Movimiento.Tipo.FIN_ASIGNACION,
        usuario=recibido_por,
        detalle=f"Devolución de {asignacion.numero} por {_nombre(asignacion.persona)}",
    )
    return asignacion

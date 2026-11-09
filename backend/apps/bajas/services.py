"""Caso de uso: dar de baja bienes. Es definitivo: el bien sale del inventario activo."""

from datetime import date

from django.contrib.auth.models import AbstractBaseUser
from django.db import transaction
from django.utils import timezone

from apps.core.exceptions import ReglaDeNegocio
from apps.inventario.models import Bien, Movimiento
from apps.inventario.services import CambioBien, registrar_movimientos
from apps.prestamos.models import PrestamoItem

from .models import Baja, BajaItem

MAX_BIENES_POR_BAJA = 500


def _lista(codigos: set[str]) -> str:
    return ", ".join(sorted(codigos))


@transaction.atomic
def dar_de_baja(
    *,
    fecha: date,
    motivo: str,
    descripcion: str,
    autorizada_por: str,
    codigos: list[str],
    usuario: AbstractBaseUser,
) -> Baja:
    if not codigos:
        raise ReglaDeNegocio("Escanee o escriba al menos un código.", "codigos")
    if len(codigos) > MAX_BIENES_POR_BAJA:
        raise ReglaDeNegocio(f"Máximo {MAX_BIENES_POR_BAJA} bienes por acta.", "codigos")
    repetidos = {c for c in codigos if codigos.count(c) > 1}
    if repetidos:
        raise ReglaDeNegocio(f"Códigos repetidos: {_lista(repetidos)}.", "codigos")
    if fecha > timezone.localdate():
        raise ReglaDeNegocio("La fecha de la baja no puede ser futura.", "fecha")
    if not descripcion.strip():
        raise ReglaDeNegocio("Explique qué pasó con los bienes.", "descripcion")
    if not autorizada_por.strip():
        raise ReglaDeNegocio("Indique quién autoriza la baja.", "autorizada_por")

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
        raise ReglaDeNegocio(f"Ya están dados de baja: {_lista(retirados)}.", "codigos")
    prestados = set(
        PrestamoItem.objects.filter(bien__in=bienes, devuelto_en__isnull=True).values_list(
            "bien__codigo", flat=True
        )
    )
    if prestados:
        raise ReglaDeNegocio(
            f"Están prestados; reciba primero la devolución: {_lista(prestados)}.", "codigos"
        )

    baja = Baja.objects.create(
        fecha=fecha,
        motivo=motivo,
        descripcion=descripcion.strip(),
        autorizada_por=autorizada_por.strip(),
        registrada_por=usuario,
    )
    BajaItem.objects.bulk_create(
        BajaItem(baja=baja, bien=b, estado=b.estado, valor=b.valor) for b in bienes
    )
    Bien.objects.filter(pk__in=[b.pk for b in bienes]).update(activo=False)
    registrar_movimientos(
        cambios=[CambioBien(b, b.estado) for b in bienes],
        tipo=Movimiento.Tipo.BAJA,
        usuario=usuario,
        detalle=f"{baja.numero}: {baja.get_motivo_display()}",
    )
    return baja


def adjuntar_soporte(*, baja: Baja, archivo) -> Baja:
    baja.soporte.save(archivo.name, archivo, save=True)
    return baja

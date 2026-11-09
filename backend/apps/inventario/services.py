"""Casos de uso del inventario. Toda escritura de bienes y kardex pasa por aquí."""

from dataclasses import dataclass, field
from datetime import date
from decimal import Decimal
from urllib.parse import urlsplit

from django.conf import settings
from django.contrib.auth.models import AbstractBaseUser
from django.core.files.uploadedfile import UploadedFile
from django.db import transaction
from django.utils import timezone

from apps.core.exceptions import ReglaDeNegocio
from apps.core.models import Institucion

from .models import Bien, Categoria, Consecutivo, Entrada, Marca, Movimiento, Ubicacion
from .rotulos import DatosRotulo, Formato, Papel, generar_pdf, generar_pdf_etiquetas

MAX_UNIDADES_POR_ITEM = 500
DIGITOS_CODIGO = 5


@dataclass(frozen=True)
class ItemEntrada:
    nombre: str
    categoria: Categoria
    ubicacion: Ubicacion
    cantidad: int = 1
    marca: Marca | None = None
    modelo: str = ""
    especificaciones: str = ""
    valor_unitario: Decimal = Decimal("0")
    piezas: int = 1
    estado: str = Bien.Estado.BUENO
    seriales: list[str] = field(default_factory=list)


def asignar_codigos(prefijo: str, cantidad: int) -> list[str]:
    """Reserva `cantidad` códigos seguidos del prefijo. Corre dentro de una transacción."""
    consecutivo, _ = Consecutivo.objects.select_for_update().get_or_create(prefijo=prefijo)
    inicio = consecutivo.ultimo + 1
    consecutivo.ultimo += cantidad
    consecutivo.save(update_fields=["ultimo"])
    return [f"{prefijo}-{n:0{DIGITOS_CODIGO}d}" for n in range(inicio, inicio + cantidad)]


def _validar_item(item: ItemEntrada, posicion: int) -> None:
    campo = f"items[{posicion}]"
    if not 1 <= item.cantidad <= MAX_UNIDADES_POR_ITEM:
        raise ReglaDeNegocio(f"La cantidad debe estar entre 1 y {MAX_UNIDADES_POR_ITEM}.", campo)
    if item.piezas < 1:
        raise ReglaDeNegocio("Un bien tiene al menos una pieza.", campo)
    if len(item.seriales) > item.cantidad:
        raise ReglaDeNegocio("Hay más seriales que unidades.", campo)
    if not item.categoria.activo:
        raise ReglaDeNegocio(f"La categoría {item.categoria} está inactiva.", campo)
    if not item.ubicacion.activo:
        raise ReglaDeNegocio(f"La ubicación {item.ubicacion} está inactiva.", campo)
    if item.marca is not None and not item.marca.activo:
        raise ReglaDeNegocio(f"La marca {item.marca} está inactiva.", campo)


@transaction.atomic
def registrar_entrada(
    *,
    usuario: AbstractBaseUser,
    tipo: str,
    fecha: date,
    origen: str,
    items: list[ItemEntrada],
    documento_referencia: str = "",
    observaciones: str = "",
) -> Entrada:
    """Registra la entrada, crea un bien con código único por unidad y su ingreso en el kardex."""
    if not items:
        raise ReglaDeNegocio("La entrada debe tener al menos un bien.", "items")
    if fecha > timezone.localdate():
        raise ReglaDeNegocio("La fecha de la entrada no puede ser futura.", "fecha")
    for posicion, item in enumerate(items):
        _validar_item(item, posicion)

    entrada = Entrada.objects.create(
        tipo=tipo,
        fecha=fecha,
        origen=origen,
        documento_referencia=documento_referencia,
        observaciones=observaciones,
        registrada_por=usuario,
    )

    bienes: list[Bien] = []
    for item in items:
        codigos = asignar_codigos(item.categoria.prefijo, item.cantidad)
        seriales = item.seriales + [""] * (item.cantidad - len(item.seriales))
        bienes += [
            Bien(
                codigo=codigo,
                nombre=item.nombre,
                categoria=item.categoria,
                marca=item.marca,
                modelo=item.modelo,
                serial=serial,
                especificaciones=item.especificaciones,
                valor=item.valor_unitario,
                piezas=item.piezas,
                estado=item.estado,
                ubicacion=item.ubicacion,
                entrada=entrada,
            )
            for codigo, serial in zip(codigos, seriales, strict=True)
        ]
    Bien.objects.bulk_create(bienes)

    detalle = f"{entrada.get_tipo_display()} - {origen}"[:255]
    Movimiento.objects.bulk_create(
        Movimiento(
            bien=bien,
            tipo=Movimiento.Tipo.INGRESO,
            ubicacion_destino=bien.ubicacion,
            estado=bien.estado,
            detalle=detalle,
            usuario=usuario,
        )
        for bien in bienes
    )
    return entrada


def adjuntar_soporte(*, entrada: Entrada, archivo) -> Entrada:
    entrada.soporte.save(archivo.name, archivo, save=True)
    return entrada


MAX_ROTULOS_POR_PDF = 1000


def url_ficha(codigo: str) -> str:
    """Dirección que lleva el QR del rótulo.

    Corta y en mayúsculas (HTTPS://COLEGIO.CO/B/TEC-00012) para que el QR use el modo
    alfanumérico: menos cuadritos, cada uno más grande, y se lee desde más lejos.
    Si el front vive en una subcarpeta, se deja tal cual (esa ruta distingue mayúsculas).
    """
    base = settings.FRONTEND_URL.rstrip("/")
    if urlsplit(base).path:
        return f"{base}/b/{codigo}"
    return f"{base}/B/{codigo}".upper()


def generar_rotulos(
    *,
    bienes: list[Bien],
    formato: Formato,
    inicio: int = 1,
    codigos_pedidos: list[str] | None = None,
    papel: Papel = Papel.CARTA_30,
) -> bytes:
    """PDF de rótulos para impresión por lotes o reimpresión de rótulos dañados."""
    if codigos_pedidos:
        faltan = sorted(set(codigos_pedidos) - {b.codigo for b in bienes})
        if faltan:
            raise ReglaDeNegocio(
                f"No existen o están dados de baja: {', '.join(faltan)}.", "codigos"
            )
    if not bienes:
        raise ReglaDeNegocio("No hay bienes para rotular con ese criterio.")
    if len(bienes) > MAX_ROTULOS_POR_PDF:
        raise ReglaDeNegocio(f"Máximo {MAX_ROTULOS_POR_PDF} rótulos por archivo.")
    datos = [DatosRotulo(b.codigo, b.nombre, str(b.ubicacion)) for b in bienes]
    institucion = Institucion.actual().nombre
    if papel != Papel.CARTA_30:
        return generar_pdf_etiquetas(
            datos, papel=papel, formato=formato, institucion=institucion, url_ficha=url_ficha
        )
    return generar_pdf(
        datos, formato=formato, institucion=institucion, url_ficha=url_ficha, inicio=inicio
    )


@dataclass(frozen=True)
class CambioBien:
    bien: Bien
    estado: str
    piezas: int | None = None


def registrar_movimientos(
    *,
    cambios: list[CambioBien],
    tipo: str,
    usuario: AbstractBaseUser,
    detalle: str = "",
) -> None:
    """Deja en el kardex un movimiento por bien y actualiza su estado y piezas si cambiaron.

    Lo usan otros módulos (préstamos, bajas) para no escribir el kardex por su cuenta.
    """
    cambiados = []
    for cambio in cambios:
        bien = cambio.bien
        piezas = bien.piezas if cambio.piezas is None else cambio.piezas
        if (bien.estado, bien.piezas) != (cambio.estado, piezas):
            bien.estado, bien.piezas = cambio.estado, piezas
            cambiados.append(bien)
    if cambiados:
        Bien.objects.bulk_update(cambiados, ["estado", "piezas"])
    Movimiento.objects.bulk_create(
        Movimiento(
            bien=c.bien,
            tipo=tipo,
            ubicacion_origen=c.bien.ubicacion,
            ubicacion_destino=c.bien.ubicacion,
            estado=c.estado,
            detalle=detalle[:255],
            usuario=usuario,
        )
        for c in cambios
    )


MAX_BIENES_POR_TRASLADO = 500


@transaction.atomic
def trasladar_bienes(
    *,
    codigos: list[str],
    destino: Ubicacion,
    usuario: AbstractBaseUser,
    motivo: str = "",
) -> list[Bien]:
    """Cambia la ubicación de uno o varios bienes y deja el traslado en el kardex de cada uno."""
    if not codigos:
        raise ReglaDeNegocio("Indique al menos un código.", "codigos")
    if len(codigos) > MAX_BIENES_POR_TRASLADO:
        raise ReglaDeNegocio(f"Máximo {MAX_BIENES_POR_TRASLADO} bienes por traslado.", "codigos")
    if not destino.activo:
        raise ReglaDeNegocio(f"La ubicación {destino} está inactiva.", "destino")

    bienes = list(
        Bien.objects.select_for_update(of=("self",))
        .select_related("ubicacion__sede")
        .filter(codigo__in=codigos, activo=True)
        .order_by("codigo")
    )
    faltan = sorted(set(codigos) - {b.codigo for b in bienes})
    if faltan:
        lista = ", ".join(faltan)
        raise ReglaDeNegocio(f"No existen o están dados de baja: {lista}.", "codigos")
    ya_estan = [b.codigo for b in bienes if b.ubicacion_id == destino.id]
    if ya_estan:
        lista = ", ".join(ya_estan)
        raise ReglaDeNegocio(f"Ya están en {destino}: {lista}.", "codigos")

    detalle = f"Traslado a {destino}" + (f". {motivo.strip()}" if motivo.strip() else "")
    Movimiento.objects.bulk_create(
        Movimiento(
            bien=b,
            tipo=Movimiento.Tipo.TRASLADO,
            ubicacion_origen=b.ubicacion,
            ubicacion_destino=destino,
            estado=b.estado,
            detalle=detalle[:255],
            usuario=usuario,
        )
        for b in bienes
    )
    for bien in bienes:
        bien.ubicacion = destino
    Bien.objects.bulk_update(bienes, ["ubicacion"])
    return bienes


@transaction.atomic
def cambiar_foto(*, bien: Bien, foto: UploadedFile | None) -> Bien:
    """Pone, cambia o quita (`foto=None`) la foto del bien. El archivo anterior se borra."""
    anterior = bien.foto.name if bien.foto else ""
    bien.foto = foto or ""
    bien.save(update_fields=["foto"])
    if anterior and anterior != bien.foto.name:
        # ponytail: se borra del disco al confirmar; con S3 o Railway Volumes es igual vía storage.
        storage = bien.foto.storage
        transaction.on_commit(lambda: storage.delete(anterior))
    return bien

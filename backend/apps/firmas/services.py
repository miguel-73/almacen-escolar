"""Firmar un acta: identidad confirmada con la clave, trazo dibujado y contenido sellado."""

import base64
import binascii
import secrets
from io import BytesIO
from typing import Any

from django.contrib.auth.models import AbstractBaseUser
from django.core.files.base import ContentFile
from django.db import IntegrityError, transaction
from PIL import Image, ImageOps, UnidentifiedImageError

from apps.core.exceptions import ReglaDeNegocio
from apps.usuarios.models import Perfil

from .documentos import TipoDocumento, huella
from .models import Firma

ALFABETO = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"  # sin 0/O ni 1/I para dictarlo sin errores
FIRMA_MAXIMA = 400 * 1024


def nuevo_codigo() -> str:
    """Código de verificación de 12 caracteres (60 bits) en grupos de cuatro: K7QF-2M9X-PA4C."""
    letras = "".join(secrets.choice(ALFABETO) for _ in range(12))
    return f"{letras[:4]}-{letras[4:8]}-{letras[8:]}"


def leer_trazo(datos: str) -> bytes:
    """Recibe el trazo como data URL PNG; exige que sea una imagen real y que tenga tinta."""
    try:
        crudo = base64.b64decode(datos.split(",", 1)[-1], validate=True)
    except (binascii.Error, ValueError) as error:
        raise ReglaDeNegocio("La firma no llegó bien. Vuelva a firmar.", "imagen") from error
    if len(crudo) > FIRMA_MAXIMA:
        raise ReglaDeNegocio("La firma es demasiado grande.", "imagen")
    try:
        imagen = Image.open(BytesIO(crudo))
        imagen.load()
    except (UnidentifiedImageError, OSError) as error:
        raise ReglaDeNegocio("La firma no es una imagen válida.", "imagen") from error
    if imagen.format != "PNG":
        raise ReglaDeNegocio("La firma debe ser PNG.", "imagen")
    alfa = imagen.convert("RGBA").getchannel("A")
    tinta = sum(alfa.histogram()[41:])
    if tinta < 150:
        raise ReglaDeNegocio("Dibuje su firma antes de firmar.", "imagen")
    return crudo


@transaction.atomic
def firmar(
    *,
    tipo: TipoDocumento,
    objeto: Any,
    papel: str,
    usuario: AbstractBaseUser,
    clave: str,
    trazo: str = "",
    usar_guardada: bool = False,
    guardar: bool = False,
    ip: str | None = None,
    navegador: str = "",
) -> Firma:
    definicion = tipo.papel(papel)
    if definicion is None:
        raise ReglaDeNegocio("Ese papel no existe en este documento.", "papel")
    if not definicion.puede(usuario, objeto):
        raise ReglaDeNegocio(f"No le corresponde firmar como «{definicion.nombre}».", "papel")
    # La clave confirma que quien firma es la persona de la sesión y no alguien en su equipo.
    if not usuario.check_password(clave):
        raise ReglaDeNegocio("La clave no es correcta.", "clave")
    if Firma.objects.filter(documento=tipo.clave, documento_id=objeto.pk, papel=papel).exists():
        raise ReglaDeNegocio("Ese papel ya está firmado.", "papel")

    perfil, _ = Perfil.objects.get_or_create(usuario=usuario)
    if usar_guardada:
        if not perfil.firma:
            raise ReglaDeNegocio("No tiene una firma guardada.", "imagen")
        with perfil.firma.open("rb") as archivo:
            png = archivo.read()
    else:
        png = leer_trazo(trazo)
        if guardar:
            anterior = perfil.firma.name if perfil.firma else ""
            perfil.firma.save("firma.png", ContentFile(limpiar_firma(png)), save=True)
            if anterior:
                storage = perfil.firma.storage
                transaction.on_commit(lambda: storage.delete(anterior))

    firma = Firma(
        documento=tipo.clave,
        documento_id=objeto.pk,
        papel=papel,
        firmante=usuario,
        nombre=usuario.get_full_name() or usuario.get_username(),
        huella=huella(tipo, objeto),
        codigo=nuevo_codigo(),
        ip=ip,
        navegador=navegador[:255],
    )
    # El nombre del archivo es al azar: no se deduce del código impreso en el acta.
    firma.imagen.save(f"{secrets.token_hex(16)}.png", ContentFile(png), save=False)
    try:
        with transaction.atomic():
            firma.save()
    except IntegrityError as error:
        raise ReglaDeNegocio("Ese papel ya está firmado.", "papel") from error
    return firma


TINTA = (11, 29, 58)  # azul de tinta: la firma guardada sale igual venga de donde venga
FOTO_MAXIMA = 8 * 1024 * 1024


def limpiar_firma(contenido: bytes) -> bytes:
    """Deja lista una firma dibujada, escaneada o fotografiada sobre papel.

    El papel queda transparente (el umbral sale del tono del propio papel, así sirve con
    sombra o luz amarilla), la tinta en un solo color, recortada al trazo y en máximo 900 x 300.
    """
    if len(contenido) > FOTO_MAXIMA:
        raise ReglaDeNegocio("La imagen pesa más de 8 MB.", "imagen")
    try:
        original = Image.open(BytesIO(contenido))
        original.load()
    except (UnidentifiedImageError, OSError) as error:
        raise ReglaDeNegocio("No es una imagen válida.", "imagen") from error
    original = ImageOps.exif_transpose(original)
    original.thumbnail((1800, 1800))
    blanco = Image.new("RGBA", original.size, "white")
    gris = Image.alpha_composite(blanco, original.convert("RGBA")).convert("L")

    histograma = gris.histogram()
    mitad, acumulado, papel = sum(histograma) / 2, 0, 255
    for tono, cantidad in enumerate(histograma):
        acumulado += cantidad
        if acumulado >= mitad:
            papel = tono
            break
    umbral = int(papel * 0.72)
    alfa = gris.point(
        lambda v: 255 if v <= umbral - 25 else 0 if v >= umbral + 25 else (umbral + 25 - v) * 5
    )
    if sum(alfa.histogram()[41:]) < 150:
        raise ReglaDeNegocio(
            "No se ve una firma en la imagen. Use fondo blanco y tinta oscura.", "imagen"
        )
    caja = alfa.getbbox()
    firma = Image.new("RGBA", gris.size, (*TINTA, 0))
    firma.putalpha(alfa)
    if caja:
        margen = 12
        firma = firma.crop(
            (
                max(0, caja[0] - margen),
                max(0, caja[1] - margen),
                min(gris.width, caja[2] + margen),
                min(gris.height, caja[3] + margen),
            )
        )
    firma.thumbnail((900, 300))
    salida = BytesIO()
    firma.save(salida, format="PNG", optimize=True)
    return salida.getvalue()


@transaction.atomic
def guardar_firma(*, usuario: AbstractBaseUser, clave: str, contenido: bytes) -> Perfil:
    """Guarda la firma de la persona para usarla al firmar actas. Pide la clave: cambiar la
    firma de alguien es tan delicado como firmar por él."""
    if not usuario.check_password(clave):
        raise ReglaDeNegocio("La clave no es correcta.", "clave")
    png = limpiar_firma(contenido)
    perfil, _ = Perfil.objects.get_or_create(usuario=usuario)
    anterior = perfil.firma.name if perfil.firma else ""
    perfil.firma.save("firma.png", ContentFile(png), save=True)
    if anterior:
        storage = perfil.firma.storage
        transaction.on_commit(lambda: storage.delete(anterior))
    return perfil


def borrar_firma_guardada(*, usuario: AbstractBaseUser) -> None:
    perfil = Perfil.objects.filter(usuario=usuario).first()
    if perfil and perfil.firma:
        anterior = perfil.firma.name
        perfil.firma = ""
        perfil.save(update_fields=["firma"])
        storage = perfil.firma.storage
        transaction.on_commit(lambda: storage.delete(anterior))

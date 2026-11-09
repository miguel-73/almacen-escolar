"""Archivos subidos (escudo, fotos, soportes, firmas) sin carpeta pública.

La API entrega a quien tiene sesión un enlace firmado que vence; el enlace se sirve sin
cabeceras de autenticación para que funcione en una etiqueta <img>. Sin firma válida, 404.
"""

import mimetypes
from collections.abc import Callable
from contextvars import ContextVar

from django.core import signing
from django.core.files.storage import default_storage
from django.db.models.fields.files import FieldFile
from django.http import FileResponse, Http404, HttpRequest
from django.urls import reverse
from rest_framework import serializers

SAL = "archivos-privados"
# La petición en curso: así el enlace sale completo aunque el serializador no reciba contexto.
_peticion: ContextVar[HttpRequest | None] = ContextVar("peticion", default=None)


class PeticionActualMiddleware:
    def __init__(self, siguiente: Callable[[HttpRequest], object]) -> None:
        self.siguiente = siguiente

    def __call__(self, request: HttpRequest):
        marca = _peticion.set(request)
        try:
            return self.siguiente(request)
        finally:
            _peticion.reset(marca)


VIGENCIA = 12 * 60 * 60  # segundos: una jornada de trabajo


def url_firmada(request: HttpRequest | None, archivo: FieldFile | str | None) -> str | None:
    nombre = archivo if isinstance(archivo, str) else (archivo.name if archivo else "")
    if not nombre:
        return None
    ruta = reverse("archivo", args=[signing.TimestampSigner(salt=SAL).sign_object(nombre)])
    request = request or _peticion.get()
    return request.build_absolute_uri(ruta) if request else ruta


def abrir(token: str) -> FileResponse:
    try:
        nombre = signing.TimestampSigner(salt=SAL).unsign_object(token, max_age=VIGENCIA)
    except signing.BadSignature as error:
        raise Http404 from error
    if not isinstance(nombre, str) or not default_storage.exists(nombre):
        raise Http404
    tipo = mimetypes.guess_type(nombre)[0] or "application/octet-stream"
    respuesta = FileResponse(default_storage.open(nombre, "rb"), content_type=tipo)
    respuesta["Cache-Control"] = "private, max-age=3600"
    respuesta["X-Content-Type-Options"] = "nosniff"
    return respuesta


class _Privado:
    def to_representation(self, valor):
        if not valor:
            return None
        return url_firmada(self.context.get("request"), valor)


class ArchivoPrivado(_Privado, serializers.FileField):
    """Como FileField, pero entrega un enlace firmado en vez de la ruta pública."""


class ImagenPrivada(_Privado, serializers.ImageField):
    """Como ImageField, pero entrega un enlace firmado en vez de la ruta pública."""

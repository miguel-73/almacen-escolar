"""Almacenamiento de archivos dentro de la base de datos (ver ArchivoGuardado)."""

from django.core.files.base import ContentFile, File
from django.core.files.storage import Storage
from django.utils.deconstruct import deconstructible


@deconstructible
class AlmacenEnBaseDeDatos(Storage):
    """Guarda y lee los archivos en la tabla core_archivoguardado.

    Los enlaces los da apps/core/archivos.py (firmados y con vencimiento), nunca esta clase.
    """

    @staticmethod
    def _modelo():
        from .models import ArchivoGuardado

        return ArchivoGuardado

    def _open(self, name: str, mode: str = "rb") -> File:
        archivo = self._modelo().objects.filter(nombre=name).first()
        if archivo is None:
            raise FileNotFoundError(name)
        return ContentFile(bytes(archivo.contenido), name=name)

    def _save(self, name: str, content: File) -> str:
        content.seek(0)
        datos = content.read()
        self._modelo().objects.update_or_create(
            nombre=name, defaults={"contenido": datos, "tamano": len(datos)}
        )
        return name

    def exists(self, name: str) -> bool:
        return self._modelo().objects.filter(nombre=name).exists()

    def delete(self, name: str) -> None:
        self._modelo().objects.filter(nombre=name).delete()

    def size(self, name: str) -> int:
        archivo = self._modelo().objects.filter(nombre=name).values("tamano").first()
        if archivo is None:
            raise FileNotFoundError(name)
        return archivo["tamano"]

    def url(self, name: str) -> str:
        from .archivos import url_firmada

        return url_firmada(None, name) or ""

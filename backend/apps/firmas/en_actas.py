"""Lleva las firmas electrónicas al PDF del acta: el trazo, quién, cuándo y el código."""

from django.conf import settings
from django.utils import timezone

from apps.core.actas import LineaFirma

from .documentos import TIPOS
from .selectors import firmas_de


def lineas_de_firma(tipo: str, documento_id: int, sin_firmar: dict[str, str]) -> list[LineaFirma]:
    """Una línea por papel. `sin_firmar` da el nombre a mostrar mientras nadie haya firmado."""
    hechas = firmas_de(tipo, documento_id)
    lineas = []
    for papel in TIPOS[tipo].papeles:
        firma = hechas.get(papel.clave)
        if firma is None:
            lineas.append(LineaFirma(sin_firmar.get(papel.clave, ""), papel.nombre))
            continue
        with firma.imagen.open("rb") as archivo:
            trazo = archivo.read()
        cuando = timezone.localtime(firma.fecha)
        lineas.append(
            LineaFirma(
                firma.nombre,
                papel.nombre,
                trazo,
                f"Firmado electrónicamente el {cuando:%d/%m/%Y %H:%M} · código {firma.codigo}",
            )
        )
    return lineas


def leyenda_verificacion(tipo: str, documento_id: int) -> str:
    if not firmas_de(tipo, documento_id):
        return ""
    return (
        "Las firmas electrónicas de esta acta se verifican en "
        f"{settings.FRONTEND_URL}/verificar con el código impreso bajo cada una."
    )

from typing import Any

from .documentos import TIPOS, huella
from .models import Firma


def firmas_de(tipo: str, documento_id: int) -> dict[str, Firma]:
    """Las firmas de un documento, por papel."""
    return {f.papel: f for f in Firma.objects.filter(documento=tipo, documento_id=documento_id)}


def verificar(codigo: str) -> dict[str, Any] | None:
    """Lo que se puede consultar sin sesión con el código impreso bajo una firma."""
    firma = Firma.objects.filter(codigo=codigo.strip().upper()).first()
    if firma is None:
        return None
    tipo = TIPOS[firma.documento]
    objeto = tipo.modelo.objects.filter(pk=firma.documento_id).first()
    definicion = tipo.papel(firma.papel)
    return {
        "codigo": firma.codigo,
        "documento": tipo.titulo,
        "numero": getattr(objeto, "numero", "") if objeto else "",
        "papel": definicion.nombre if definicion else firma.papel,
        "firmante": firma.nombre,
        "fecha": firma.fecha,
        "integro": bool(objeto) and huella(tipo, objeto) == firma.huella,
        "huella": firma.huella,
    }

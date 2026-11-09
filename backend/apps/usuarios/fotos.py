"""La foto de perfil de una persona, para mostrarla junto a su nombre en cualquier lista."""

from django.core.exceptions import ObjectDoesNotExist

from apps.core.archivos import url_firmada


def foto_de(usuario) -> str | None:
    """Enlace firmado a la foto; usa `select_related("...__perfil")` para no consultar de más."""
    if usuario is None:
        return None
    try:
        perfil = usuario.perfil
    except ObjectDoesNotExist:
        return None
    return url_firmada(None, perfil.foto) if perfil.foto else None

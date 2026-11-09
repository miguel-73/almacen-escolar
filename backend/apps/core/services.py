"""Datos del colegio."""

from typing import Any

from django.db import transaction

from .models import Institucion


@transaction.atomic
def actualizar_institucion(*, cambios: dict[str, Any]) -> Institucion:
    """Cambia nombre, color o logo. Con `quitar_logo` borra el logo actual."""
    institucion = Institucion.actual()
    anterior = institucion.logo.name if institucion.logo else ""
    if cambios.pop("quitar_logo", False):
        institucion.logo = ""
    for campo, valor in cambios.items():
        setattr(institucion, campo, valor)
    institucion.full_clean()
    institucion.save()
    if anterior and anterior != (institucion.logo.name if institucion.logo else ""):
        storage = institucion.logo.storage
        transaction.on_commit(lambda: storage.delete(anterior))
    return institucion

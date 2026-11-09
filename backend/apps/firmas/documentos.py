"""Qué documentos se firman, quién firma en cada papel y qué contenido queda sellado.

El contenido sellado son los datos que el acta compromete (número, fecha, bienes, valores);
no entra lo que cambia por la vida normal del documento, como una devolución posterior.
"""

import hashlib
import json
from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from django.contrib.auth.models import AbstractBaseUser
from django.db.models import Model

from apps.asignaciones.models import Asignacion
from apps.bajas.models import Baja
from apps.usuarios.roles import Capacidad, Rol, capacidades_de, es_administrador, rol_de


@dataclass(frozen=True)
class Papel:
    clave: str
    nombre: str
    puede: Callable[[AbstractBaseUser, Any], bool]


@dataclass(frozen=True)
class TipoDocumento:
    clave: str
    titulo: str
    modelo: type[Model]
    papeles: tuple[Papel, ...]
    contenido: Callable[[Any], dict[str, Any]]
    ver: Callable[[AbstractBaseUser, Any], bool]

    def papel(self, clave: str) -> Papel | None:
        return next((p for p in self.papeles if p.clave == clave), None)


def _con(capacidad: Capacidad) -> Callable[[AbstractBaseUser, Any], bool]:
    return lambda usuario, _: capacidad in capacidades_de(usuario)


def _rol(rol: Rol) -> Callable[[AbstractBaseUser, Any], bool]:
    def puede(usuario: AbstractBaseUser, _: Any) -> bool:
        grupo = rol_de(usuario)
        return es_administrador(usuario) or (grupo is not None and grupo.name == rol.value)

    return puede


def _contenido_baja(baja: Baja) -> dict[str, Any]:
    return {
        "numero": baja.numero,
        "fecha": baja.fecha.isoformat(),
        "motivo": baja.motivo,
        "descripcion": baja.descripcion,
        "autorizada_por": baja.autorizada_por,
        "bienes": [
            [i.bien.codigo, str(i.valor), i.estado]
            for i in baja.items.select_related("bien").order_by("bien__codigo")
        ],
    }


def _contenido_asignacion(asignacion: Asignacion) -> dict[str, Any]:
    return {
        "numero": asignacion.numero,
        "fecha": asignacion.fecha.isoformat(),
        "persona": asignacion.persona_id,
        "bienes": [
            [i.bien.codigo, i.estado_entrega]
            for i in asignacion.items.select_related("bien").order_by("bien__codigo")
        ],
    }


def _ve_asignacion(usuario: AbstractBaseUser, asignacion: Asignacion) -> bool:
    capacidades = capacidades_de(usuario)
    if Capacidad.ASIGNACIONES_EDITAR in capacidades:
        return True
    return Capacidad.ASIGNACIONES_VER in capacidades and asignacion.persona_id == usuario.pk


TIPOS: dict[str, TipoDocumento] = {
    t.clave: t
    for t in (
        TipoDocumento(
            clave="baja",
            titulo="Acta de baja de bienes",
            modelo=Baja,
            papeles=(
                Papel("almacenista", "Almacenista", _con(Capacidad.BAJAS_EDITAR)),
                Papel("rectoria", "Autoriza · Rectoría", _rol(Rol.RECTORIA)),
                Papel("control_interno", "Verifica · Control interno", _rol(Rol.CONTROL_INTERNO)),
            ),
            contenido=_contenido_baja,
            ver=_con(Capacidad.BAJAS_VER),
        ),
        TipoDocumento(
            clave="asignacion",
            titulo="Acta de entrega de bienes a cargo",
            modelo=Asignacion,
            papeles=(
                Papel("entrega", "Entrega · Almacén", _con(Capacidad.ASIGNACIONES_EDITAR)),
                Papel("recibe", "Recibe", lambda usuario, a: a.persona_id == usuario.pk),
            ),
            contenido=_contenido_asignacion,
            ver=_ve_asignacion,
        ),
    )
}


def huella(tipo: TipoDocumento, objeto: Any) -> str:
    """SHA-256 del contenido sellado, siempre serializado igual."""
    texto = json.dumps(tipo.contenido(objeto), sort_keys=True, ensure_ascii=False)
    return hashlib.sha256(texto.encode()).hexdigest()

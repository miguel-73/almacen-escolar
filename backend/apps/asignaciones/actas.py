"""Acta de entrega de bienes a cargo y certificado de paz y salvo."""

from django.contrib.auth.models import AbstractBaseUser
from django.utils import timezone
from reportlab.platypus import KeepTogether, Paragraph, Spacer

from apps.core import actas
from apps.firmas.en_actas import leyenda_verificacion, lineas_de_firma
from apps.prestamos.models import PrestamoItem

from .models import Asignacion, AsignacionItem


def _pendientes(cantidad: int) -> str:
    return "bien pendiente" if cantidad == 1 else "bienes pendientes"


def _nombre(usuario: AbstractBaseUser) -> str:
    return usuario.get_full_name() or usuario.get_username()


def acta_entrega(asignacion: Asignacion) -> bytes:
    items = list(
        asignacion.items.select_related("bien__categoria", "bien__ubicacion__sede").order_by(
            "bien__codigo"
        )
    )
    persona = _nombre(asignacion.persona)
    historia = [
        actas.datos_clave(
            [
                ("Fecha", f"{asignacion.fecha:%d/%m/%Y}"),
                ("Queda a cargo de", persona),
                ("Entrega", _nombre(asignacion.entregado_por)),
            ],
            (0.2, 0.45, 0.35),
        ),
        Spacer(1, 14),
        actas.texto(
            f"{persona} recibe los bienes relacionados en el estado indicado y se compromete a "
            "cuidarlos, usarlos solo para fines del colegio y devolverlos al almacén cuando se le "
            "solicite o al terminar el año. Cualquier daño, pérdida o traslado debe informarlo de "
            "inmediato."
        ),
        Spacer(1, 6),
        *(
            [actas.texto(f"Observaciones: {asignacion.observaciones}", actas.AVISO), Spacer(1, 6)]
            if asignacion.observaciones
            else []
        ),
        Spacer(1, 8),
        actas.tabla_bienes(
            ("Código", "Bien", "Marca y modelo", "Serial", "Ubicación", "Estado"),
            [
                (
                    i.bien.codigo,
                    i.bien.nombre,
                    " ".join(
                        p for p in (i.bien.marca.nombre if i.bien.marca else "", i.bien.modelo) if p
                    )
                    or "—",
                    i.bien.serial or "—",
                    i.bien.ubicacion.nombre,
                    i.get_estado_entrega_display(),
                )
                for i in items
            ],
            (0.13, 0.2, 0.2, 0.15, 0.2, 0.12),
        ),
        Spacer(1, 6),
        actas.texto(f"Total: {len(items)} {'bien' if len(items) == 1 else 'bienes'}.", actas.AVISO),
        Spacer(1, 40),
        KeepTogether(
            [
                actas.firmas(
                    lineas_de_firma(
                        "asignacion",
                        asignacion.pk,
                        {"entrega": _nombre(asignacion.entregado_por), "recibe": persona},
                    )
                ),
                Spacer(1, 10),
                actas.texto(leyenda_verificacion("asignacion", asignacion.pk), actas.AVISO),
            ]
        ),
    ]
    return actas.construir("Acta de entrega de bienes a cargo", asignacion.numero, historia)


def pendientes_de(persona: AbstractBaseUser) -> list[tuple[str, str, str, str]]:
    """Lo que la persona todavía debe al almacén: bienes a cargo y préstamos sin devolver."""
    asignados = AsignacionItem.objects.filter(
        asignacion__persona=persona, devuelto_en__isnull=True
    ).select_related("bien", "asignacion")
    prestados = PrestamoItem.objects.filter(
        prestamo__solicitante=persona, devuelto_en__isnull=True
    ).select_related("bien", "prestamo")
    filas = [(i.bien.codigo, i.bien.nombre, "A cargo", i.asignacion.numero) for i in asignados]
    filas += [
        (i.bien.codigo, i.bien.nombre, "Prestado", f"Préstamo #{i.prestamo_id}") for i in prestados
    ]
    return sorted(filas)


def certificado_paz_y_salvo(persona: AbstractBaseUser, emitido_por: AbstractBaseUser) -> bytes:
    nombre = _nombre(persona)
    hoy = timezone.localdate()
    pendientes = pendientes_de(persona)
    numero = f"PYS-{hoy:%Y%m%d}-{persona.pk:04d}"
    if pendientes:
        cuerpo = [
            Paragraph(
                f"El almacén hace constar que <b>{actas.seguro(nombre)}</b> "
                f"<b>NO se encuentra a paz y salvo</b>: tiene {len(pendientes)} "
                f"{_pendientes(len(pendientes))} por devolver.",
                actas.NORMAL,
            ),
            Spacer(1, 12),
            actas.tabla_bienes(
                ("Código", "Bien", "Situación", "Documento"),
                pendientes,
                (0.18, 0.42, 0.15, 0.25),
            ),
        ]
    else:
        cuerpo = [
            Paragraph(
                f"El almacén certifica que <b>{actas.seguro(nombre)}</b> "
                "<b>se encuentra a paz y salvo</b>: no tiene bienes a cargo ni préstamos "
                "pendientes por devolver a la fecha.",
                actas.NORMAL,
            )
        ]
    historia = [
        actas.datos_clave(
            [
                ("Fecha", f"{hoy:%d/%m/%Y}"),
                ("Persona", nombre),
                ("Usuario", persona.get_username()),
            ],
            (0.2, 0.5, 0.3),
        ),
        Spacer(1, 16),
        *cuerpo,
        Spacer(1, 10),
        actas.texto(
            "Constancia generada por el sistema de inventario con la información registrada al "
            "momento de su expedición.",
            actas.AVISO,
        ),
        Spacer(1, 40),
        KeepTogether([actas.firmas([(_nombre(emitido_por), "Almacenista")])]),
    ]
    return actas.construir("Paz y salvo de almacén", numero, historia)

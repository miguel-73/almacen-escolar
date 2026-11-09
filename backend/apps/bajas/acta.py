"""Acta de baja en PDF: lo que se firma y se archiva."""

from decimal import Decimal

from reportlab.platypus import KeepTogether, Paragraph, Spacer

from apps.core import actas
from apps.firmas.en_actas import leyenda_verificacion, lineas_de_firma

from .models import Baja


def generar_acta(baja: Baja) -> bytes:
    items = list(
        baja.items.select_related("bien__categoria", "bien__ubicacion__sede").order_by(
            "bien__codigo"
        )
    )
    total = sum((i.valor for i in items), Decimal("0"))
    firmante = baja.registrada_por.get_full_name() or baja.registrada_por.get_username()
    historia = [
        actas.datos_clave(
            [
                ("Fecha", f"{baja.fecha:%d/%m/%Y}"),
                ("Motivo", baja.get_motivo_display()),
                ("Autoriza", baja.autorizada_por),
            ],
            (0.2, 0.3, 0.5),
        ),
        Spacer(1, 14),
        Paragraph("<b>Qué pasó</b>", actas.NORMAL),
        Spacer(1, 3),
        actas.texto(baja.descripcion),
        Spacer(1, 14),
        actas.tabla_bienes(
            ("Código", "Bien", "Categoría", "Serial", "Estado", "Valor"),
            [
                (
                    i.bien.codigo,
                    i.bien.nombre,
                    i.bien.categoria.nombre,
                    i.bien.serial or "—",
                    i.get_estado_display(),
                    actas.pesos(i.valor),
                )
                for i in items
            ],
            (0.13, 0.27, 0.16, 0.16, 0.12, 0.16),
            derecha=(5,),
            total=(
                f"Total: {len(items)} {'bien' if len(items) == 1 else 'bienes'}",
                actas.pesos(total),
            ),
        ),
        Spacer(1, 10),
        actas.texto(
            "Los bienes relacionados salen del inventario activo del colegio desde la fecha "
            "de esta acta. Su historial se conserva en el sistema.",
            actas.AVISO,
        ),
        Spacer(1, 34),
        KeepTogether(
            [
                actas.firmas(
                    lineas_de_firma(
                        "baja",
                        baja.pk,
                        {"almacenista": firmante, "rectoria": "Rectoría", "control_interno": ""},
                    )
                ),
                Spacer(1, 10),
                actas.texto(leyenda_verificacion("baja", baja.pk), actas.AVISO),
            ]
        ),
    ]
    return actas.construir("Acta de baja de bienes", baja.numero, historia)

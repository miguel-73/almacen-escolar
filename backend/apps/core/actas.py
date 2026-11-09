"""Piezas comunes de las actas en PDF (baja, entrega, paz y salvo): encabezado con el escudo
del colegio, datos clave, tabla de bienes y firmas. Cada módulo arma su contenido con esto."""

from collections.abc import Sequence
from dataclasses import dataclass
from decimal import Decimal
from io import BytesIO
from typing import Any

from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import inch
from reportlab.lib.utils import ImageReader
from reportlab.pdfgen.canvas import Canvas
from reportlab.platypus import Image, Paragraph, SimpleDocTemplate, Table, TableStyle

from .models import Institucion

VERDE = colors.HexColor("#0F5E4B")
SUAVE = colors.HexColor("#E7F2EE")
TENUE = colors.HexColor("#5A6B66")
MARGEN = 0.7 * inch
ANCHO = letter[0] - 2 * MARGEN

NORMAL = ParagraphStyle("normal", fontName="Helvetica", fontSize=9.5, leading=13)
ETIQUETA = ParagraphStyle(
    "etiqueta", parent=NORMAL, fontName="Helvetica-Bold", textColor=TENUE, fontSize=8
)
CELDA = ParagraphStyle("celda", parent=NORMAL, fontSize=8.5, leading=11)
CELDA_DERECHA = ParagraphStyle("celda_derecha", parent=CELDA, alignment=2)
ENCABEZADO = ParagraphStyle(
    "encabezado", parent=CELDA, fontName="Helvetica-Bold", textColor=colors.white
)
ENCABEZADO_DERECHA = ParagraphStyle("encabezado_derecha", parent=ENCABEZADO, alignment=2)
AVISO = ParagraphStyle("aviso", parent=NORMAL, fontSize=8.5, textColor=TENUE)


def seguro(valor: str) -> str:
    """Texto escrito por la persona: se escapa para que no se lea como formato."""
    return (
        valor.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace("\n", "<br/>")
    )


def texto(valor: str, estilo: ParagraphStyle = NORMAL) -> Paragraph:
    return Paragraph(seguro(valor), estilo)


def pesos(valor: Decimal | int | float) -> str:
    return "$ " + f"{Decimal(valor):,.0f}".replace(",", ".")


def datos_clave(pares: Sequence[tuple[str, str]], proporciones: Sequence[float]) -> Table:
    """Franja con los datos principales (fecha, motivo, persona…)."""
    tabla = Table(
        [[texto(t.upper(), ETIQUETA) for t, _ in pares], [texto(v) for _, v in pares]],
        colWidths=[ANCHO * p for p in proporciones],
    )
    tabla.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, -1), SUAVE),
                ("LINEABOVE", (0, 0), (-1, 0), 2, VERDE),
                ("TOPPADDING", (0, 0), (-1, -1), 5),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
                ("LEFTPADDING", (0, 0), (-1, -1), 8),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ]
        )
    )
    return tabla


def tabla_bienes(
    encabezados: Sequence[str],
    filas: Sequence[Sequence[str]],
    proporciones: Sequence[float],
    *,
    derecha: Sequence[int] = (),
    total: tuple[str, str] | None = None,
) -> Table:
    """Tabla de bienes con encabezado verde y, si se pasa, una fila de total."""
    datos: list[list[Any]] = [
        [
            texto(e, ENCABEZADO_DERECHA if i in derecha else ENCABEZADO)
            for i, e in enumerate(encabezados)
        ]
    ]
    for fila in filas:
        datos.append(
            [texto(v, CELDA_DERECHA if i in derecha else CELDA) for i, v in enumerate(fila)]
        )
    estilos: list[tuple[Any, ...]] = [
        ("BACKGROUND", (0, 0), (-1, 0), VERDE),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F6F9F8")]),
        ("LINEBELOW", (0, 1), (-1, -1), 0.25, colors.HexColor("#DDE3E0")),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("TOPPADDING", (0, 0), (-1, -1), 4),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
    ]
    if total:
        ultima = len(encabezados) - 1
        datos.append(
            [texto(total[0], ENCABEZADO)]
            + [""] * (ultima - 1)
            + [texto(total[1], ENCABEZADO_DERECHA)]
        )
        estilos += [("BACKGROUND", (0, -1), (-1, -1), VERDE), ("SPAN", (0, -1), (ultima - 1, -1))]
    tabla = Table(datos, colWidths=[ANCHO * p for p in proporciones], repeatRows=1)
    tabla.setStyle(TableStyle(estilos))
    return tabla


FIRMADO = ParagraphStyle("firmado", parent=CELDA, fontSize=6.8, leading=8.5, textColor=VERDE)


@dataclass(frozen=True)
class LineaFirma:
    """Un espacio de firma. Con `trazo` y `leyenda` ya está firmado electrónicamente."""

    nombre: str
    papel: str
    trazo: bytes | None = None
    leyenda: str = ""


def firmas(personas: Sequence[LineaFirma | tuple[str, str]]) -> Table:
    """Líneas de firma separadas entre sí; las firmadas llevan el trazo y su código."""
    lineas_firma = [p if isinstance(p, LineaFirma) else LineaFirma(*p) for p in personas]
    hueco = 0.3 * inch
    n = len(lineas_firma)
    ancho_firma = (ANCHO - (n - 1) * hueco) / n
    fila_trazos: list[Any] = []
    fila_nombres: list[Any] = []
    anchos: list[float] = []
    lineas: list[tuple[Any, ...]] = []
    for i, linea in enumerate(lineas_firma):
        if i:
            fila_trazos.append("")
            fila_nombres.append("")
            anchos.append(hueco)
        lineas.append(("LINEBELOW", (len(anchos), 0), (len(anchos), 0), 0.8, colors.black))
        if linea.trazo:
            trazo = Image(BytesIO(linea.trazo), width=ancho_firma * 0.85, height=0.62 * inch)
            trazo.hAlign = "LEFT"
            # Conserva la proporción del dibujo dentro del espacio de firma.
            lector = ImageReader(BytesIO(linea.trazo))
            w, h = lector.getSize()
            escala = min(ancho_firma * 0.85 / w, 0.62 * inch / h)
            trazo.drawWidth, trazo.drawHeight = w * escala, h * escala
            fila_trazos.append(trazo)
        else:
            fila_trazos.append("")
        texto_firma = f"<b>{seguro(linea.nombre)}</b><br/>{seguro(linea.papel)}"
        celdas: list[Any] = [Paragraph(texto_firma, CELDA)]
        if linea.leyenda:
            celdas.append(Paragraph(seguro(linea.leyenda), FIRMADO))
        fila_nombres.append(celdas)
        anchos.append(ancho_firma)
    tabla = Table([fila_trazos, fila_nombres], colWidths=anchos, rowHeights=[0.7 * inch, None])
    tabla.setStyle(
        TableStyle(
            [
                *lineas,
                ("LEFTPADDING", (0, 0), (-1, -1), 0),
                ("VALIGN", (0, 0), (-1, 0), "BOTTOM"),
                ("VALIGN", (0, 1), (-1, 1), "TOP"),
                ("BOTTOMPADDING", (0, 0), (-1, 0), 1),
            ]
        )
    )
    return tabla


def _logo(institucion: Institucion) -> ImageReader | None:
    if not institucion.logo:
        return None
    try:
        with institucion.logo.open("rb") as archivo:
            return ImageReader(BytesIO(archivo.read()))
    except (OSError, ValueError):
        return None


def construir(titulo: str, numero: str, historia: list[Any]) -> bytes:
    """Arma el PDF carta con el encabezado del colegio en cada página."""
    institucion = Institucion.actual()
    logo = _logo(institucion)
    salida = BytesIO()
    documento = SimpleDocTemplate(
        salida,
        pagesize=letter,
        leftMargin=MARGEN,
        rightMargin=MARGEN,
        topMargin=1.35 * inch,
        bottomMargin=0.8 * inch,
        title=f"{titulo} {numero}",
        author=institucion.nombre,
    )

    def pagina(lienzo: Canvas, doc: SimpleDocTemplate) -> None:
        ancho, alto = letter
        lienzo.saveState()
        lienzo.setFillColor(VERDE)
        lienzo.rect(0, alto - 0.18 * inch, ancho, 0.18 * inch, stroke=0, fill=1)
        lienzo.setFont("Helvetica-Bold", 9)
        lienzo.drawString(MARGEN, alto - 0.55 * inch, institucion.nombre.upper())
        lienzo.setFillColor(colors.black)
        lienzo.setFont("Helvetica-Bold", 17)
        lienzo.drawString(MARGEN, alto - 0.85 * inch, titulo)
        lienzo.setFont("Helvetica-Bold", 10)
        lienzo.setFillColor(VERDE)
        lienzo.drawString(MARGEN, alto - 1.05 * inch, numero)
        if logo:
            lado = 0.75 * inch
            lienzo.drawImage(
                logo,
                ancho - MARGEN - lado,
                alto - 1.1 * inch,
                lado,
                lado,
                preserveAspectRatio=True,
                mask="auto",
            )
        lienzo.setFont("Helvetica", 8)
        lienzo.setFillColor(TENUE)
        lienzo.drawString(MARGEN, 0.45 * inch, f"Almacén Escolar · {numero}")
        lienzo.drawRightString(ancho - MARGEN, 0.45 * inch, f"Página {doc.page}")
        lienzo.restoreState()

    documento.build(historia, onFirstPage=pagina, onLaterPages=pagina)
    return salida.getvalue()

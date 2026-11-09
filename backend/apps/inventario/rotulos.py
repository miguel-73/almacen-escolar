"""Dibujo de rótulos en PDF. No consulta la base: recibe los datos ya listos."""

from collections.abc import Callable, Sequence
from dataclasses import dataclass
from enum import StrEnum
from io import BytesIO

from reportlab.graphics import renderPDF
from reportlab.graphics.barcode.code128 import Code128
from reportlab.graphics.barcode.qr import QrCodeWidget
from reportlab.graphics.shapes import Drawing
from reportlab.lib.pagesizes import letter
from reportlab.lib.units import inch, mm
from reportlab.pdfbase.pdfmetrics import stringWidth
from reportlab.pdfgen.canvas import Canvas


class Formato(StrEnum):
    QR = "qr"
    BARRAS = "barras"


@dataclass(frozen=True)
class DatosRotulo:
    codigo: str
    nombre: str
    ubicacion: str


@dataclass(frozen=True)
class Hoja:
    """Hoja carta de 30 rótulos de 2.625 x 1 pulgadas (formato tipo 5160)."""

    columnas: int = 3
    filas: int = 10
    ancho: float = 2.625 * inch
    alto: float = 1 * inch
    margen_izquierdo: float = 0.1875 * inch
    margen_superior: float = 0.5 * inch
    paso_horizontal: float = 2.75 * inch
    paso_vertical: float = 1 * inch

    @property
    def por_hoja(self) -> int:
        return self.columnas * self.filas

    def origen(self, posicion: int) -> tuple[float, float]:
        """Esquina inferior izquierda del rótulo en la posición dada (0 = arriba a la izquierda)."""
        fila, columna = divmod(posicion, self.columnas)
        x = self.margen_izquierdo + columna * self.paso_horizontal
        y = letter[1] - self.margen_superior - (fila + 1) * self.paso_vertical
        return x, y


HOJA_CARTA_30 = Hoja()
RELLENO = 0.08 * inch


def _recortar(texto: str, fuente: str, tamano: float, ancho: float) -> str:
    if stringWidth(texto, fuente, tamano) <= ancho:
        return texto
    while texto and stringWidth(texto + "...", fuente, tamano) > ancho:
        texto = texto[:-1]
    return texto + "..."


def matriz_qr(valor: str) -> list[str]:
    """Los módulos del QR (filas de "1" y "0"), idénticos a los que se imprimen en el rótulo."""
    widget = QrCodeWidget(valor, barLevel="M")
    widget.qr.make()
    return ["".join("1" if m else "0" for m in fila) for fila in widget.qr.modules]


def _dibujar_qr(canvas: Canvas, valor: str, x: float, y: float, lado: float) -> None:
    widget = QrCodeWidget(valor, barLevel="M")
    x1, y1, x2, y2 = widget.getBounds()
    dibujo = Drawing(lado, lado, transform=[lado / (x2 - x1), 0, 0, lado / (y2 - y1), 0, 0])
    dibujo.add(widget)
    renderPDF.draw(dibujo, canvas, x, y)


def _rotulo_qr(
    canvas: Canvas,
    d: DatosRotulo,
    x: float,
    y: float,
    ancho: float,
    alto: float,
    institucion: str,
    url: str,
) -> None:
    """QR a la izquierda y los datos a la derecha. Todo escala con el alto del rótulo."""
    k = alto / inch
    relleno = RELLENO * k
    lado = alto - 2 * relleno
    _dibujar_qr(canvas, url, x + relleno, y + relleno, lado)
    tx = x + 2 * relleno + lado
    libre = ancho - (tx - x) - relleno
    lineas = [
        ("Helvetica", 6 * k, alto - 0.2 * inch * k, institucion),
        ("Helvetica-Bold", 12 * k, 0.46 * inch * k, d.codigo),
        ("Helvetica", 7 * k, 0.28 * inch * k, d.nombre),
        ("Helvetica", 6 * k, 0.14 * inch * k, d.ubicacion),
    ]
    for fuente, tamano, alto_linea, texto in lineas:
        canvas.setFont(fuente, tamano)
        canvas.drawString(tx, y + alto_linea, _recortar(texto, fuente, tamano, libre))


def _rotulo_barras(
    canvas: Canvas, d: DatosRotulo, x: float, y: float, ancho: float, alto: float, institucion: str
) -> None:
    k = alto / inch
    util = ancho - 2 * RELLENO * k
    centro = x + ancho / 2
    canvas.setFont("Helvetica", 6 * k)
    canvas.drawCentredString(
        centro, y + alto - 0.15 * inch * k, _recortar(institucion, "Helvetica", 6 * k, util)
    )
    barras = Code128(
        d.codigo, barHeight=0.42 * inch * k, barWidth=k, humanReadable=False, quiet=False
    )
    if barras.width > util:
        barras = Code128(
            d.codigo,
            barHeight=0.42 * inch * k,
            barWidth=k * util / barras.width,
            humanReadable=False,
            quiet=False,
        )
    barras.drawOn(canvas, centro - barras.width / 2, y + 0.3 * inch * k)
    canvas.setFont("Helvetica-Bold", 8 * k)
    canvas.drawCentredString(centro, y + 0.17 * inch * k, d.codigo)
    canvas.setFont("Helvetica", 6 * k)
    canvas.drawCentredString(
        centro, y + 0.06 * inch * k, _recortar(d.nombre, "Helvetica", 6 * k, util)
    )


def _dibujar(
    canvas: Canvas,
    datos: DatosRotulo,
    x: float,
    y: float,
    ancho: float,
    alto: float,
    formato: "Formato",
    institucion: str,
    url_ficha: Callable[[str], str],
) -> None:
    if formato == Formato.QR:
        _rotulo_qr(canvas, datos, x, y, ancho, alto, institucion, url_ficha(datos.codigo))
    else:
        _rotulo_barras(canvas, datos, x, y, ancho, alto, institucion)


class Papel(StrEnum):
    """Hoja carta de 30 o rollo de impresora de etiquetas (una etiqueta por página)."""

    CARTA_30 = "carta30"
    ETIQUETA_50X25 = "e50x25"
    ETIQUETA_60X40 = "e60x40"
    ETIQUETA_100X50 = "e100x50"


MEDIDAS_ETIQUETA: dict[Papel, tuple[float, float]] = {
    Papel.ETIQUETA_50X25: (50 * mm, 25 * mm),
    Papel.ETIQUETA_60X40: (60 * mm, 40 * mm),
    Papel.ETIQUETA_100X50: (100 * mm, 50 * mm),
}


def generar_pdf_etiquetas(
    rotulos: Sequence[DatosRotulo],
    *,
    papel: Papel,
    formato: "Formato",
    institucion: str,
    url_ficha: Callable[[str], str],
) -> bytes:
    """Una página por rótulo, del tamaño exacto de la etiqueta: sin márgenes en blanco."""
    ancho, alto = MEDIDAS_ETIQUETA[papel]
    buffer = BytesIO()
    canvas = Canvas(buffer, pagesize=(ancho, alto))
    canvas.setTitle("Rótulos")
    for datos in rotulos:
        _dibujar(canvas, datos, 0, 0, ancho, alto, formato, institucion, url_ficha)
        canvas.showPage()
    canvas.save()
    return buffer.getvalue()


def generar_pdf(
    rotulos: Sequence[DatosRotulo],
    *,
    formato: Formato,
    institucion: str,
    url_ficha: Callable[[str], str],
    inicio: int = 1,
    hoja: Hoja = HOJA_CARTA_30,
) -> bytes:
    """Arma el PDF. `inicio` es la casilla (1 a 30) donde empieza, para reusar hojas usadas."""
    buffer = BytesIO()
    canvas = Canvas(buffer, pagesize=letter)
    canvas.setTitle("Rótulos")
    posicion = inicio - 1
    for datos in rotulos:
        if posicion == hoja.por_hoja:
            canvas.showPage()
            posicion = 0
        x, y = hoja.origen(posicion)
        _dibujar(canvas, datos, x, y, hoja.ancho, hoja.alto, formato, institucion, url_ficha)
        posicion += 1
    canvas.save()
    return buffer.getvalue()

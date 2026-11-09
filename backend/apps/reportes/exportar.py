"""Excel y PDF de cualquier reporte del catálogo, con encabezado de la institución."""

from dataclasses import dataclass
from datetime import date, datetime
from decimal import Decimal
from io import BytesIO
from itertools import groupby
from typing import Any

from django.utils import timezone
from openpyxl import Workbook
from openpyxl.chart import BarChart, DoughnutChart, Reference
from openpyxl.chart.label import DataLabelList
from openpyxl.chart.series import DataPoint
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter
from reportlab.lib import colors
from reportlab.lib.pagesizes import landscape, letter
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import inch
from reportlab.lib.utils import ImageReader
from reportlab.pdfgen.canvas import Canvas
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from apps.core.models import Institucion

from .catalogo import Columna, Resultado, Tipo, sumar
from .dibujos import ESTADOS, OTROS, SERIES, dibujo_de
from .graficas import graficas_de

VERDE = "0F5E4B"
VERDE_CLARO = "E7F2EE"
GRIS = "F4F6F5"
NUMERICOS = {Tipo.NUMERO, Tipo.PESOS}


@dataclass
class Seccion:
    titulo: str | None
    filas: list[dict[str, Any]]
    subtotales: dict[str, Decimal | int]


def secciones(resultado: Resultado) -> list[Seccion]:
    """Parte las filas por la columna de agrupación (ya vienen ordenadas)."""
    reporte = resultado.reporte
    if not reporte.agrupar_por:
        return [Seccion(None, resultado.filas, {})]
    return [
        Seccion(str(titulo), filas, sumar(reporte, filas))
        for titulo, grupo in groupby(resultado.filas, key=lambda f: f[reporte.agrupar_por])
        for filas in [list(grupo)]
    ]


def columnas_visibles(resultado: Resultado) -> list[Columna]:
    """La columna de agrupación sale como título de cada grupo, no en cada fila."""
    return [c for c in resultado.reporte.columnas if c.clave != resultado.reporte.agrupar_por]


def texto(valor: Any, tipo: Tipo) -> str:
    if valor is None or valor == "":
        return ""
    if tipo == Tipo.PESOS:
        return "$ " + f"{Decimal(valor):,.0f}".replace(",", ".")
    if tipo == Tipo.NUMERO:
        return f"{valor:,}".replace(",", ".")
    if tipo == Tipo.FECHA_HORA and isinstance(valor, datetime):
        local = timezone.localtime(valor) if timezone.is_aware(valor) else valor
        return f"{local:%d/%m/%Y %H:%M}"
    if tipo == Tipo.FECHA and isinstance(valor, date):
        return f"{valor:%d/%m/%Y}"
    return str(valor)


def nombre_archivo(resultado: Resultado, extension: str) -> str:
    return f"{resultado.reporte.clave}_{resultado.generado:%Y%m%d_%H%M}.{extension}"


def _subtitulo(resultado: Resultado) -> str:
    partes = [f"Generado el {resultado.generado:%d/%m/%Y a las %H:%M}"]
    if resultado.filtros_aplicados:
        partes.append("; ".join(f"{t}: {v}" for t, v in resultado.filtros_aplicados))
    return " · ".join(partes)


# ---------------------------------------------------------------- Excel


def a_excel(resultado: Resultado) -> bytes:
    reporte = resultado.reporte
    columnas = columnas_visibles(resultado)
    libro = Workbook()
    hoja = libro.active
    hoja.title = reporte.titulo[:31]
    ancho = len(columnas)

    hoja.append([Institucion.actual().nombre])
    hoja.append([reporte.titulo])
    hoja.append([_subtitulo(resultado)])
    hoja["A1"].font = Font(bold=True, size=14, color=VERDE)
    hoja["A2"].font = Font(bold=True, size=12)
    hoja["A3"].font = Font(italic=True, size=9, color="666666")
    if reporte.nota:
        hoja.append([reporte.nota])
        hoja.cell(hoja.max_row, 1).font = Font(
            bold=reporte.ejemplo, size=9, color="B45309" if reporte.ejemplo else "666666"
        )
    hoja.append([])

    hoja.append([c.titulo for c in columnas])
    fila_encabezado = hoja.max_row
    for celda in hoja[fila_encabezado]:
        celda.font = Font(bold=True, color="FFFFFF")
        celda.fill = PatternFill("solid", fgColor=VERDE)
        celda.alignment = Alignment(vertical="center")

    def poner(fila: list[Any], estilo: str | None = None) -> None:
        hoja.append(fila)
        for indice, celda in enumerate(hoja[hoja.max_row]):
            tipo = columnas[indice].tipo if indice < ancho else Tipo.TEXTO
            if tipo == Tipo.PESOS:
                celda.number_format = '"$" #,##0'
            elif tipo == Tipo.FECHA:
                celda.number_format = "dd/mm/yyyy"
            elif tipo == Tipo.FECHA_HORA:
                celda.number_format = "dd/mm/yyyy hh:mm"
            if estilo:
                celda.font = Font(bold=True)
                celda.fill = PatternFill("solid", fgColor=estilo)
        if estilo == VERDE_CLARO:
            hoja.cell(hoja.max_row, 1).font = Font(bold=True, color=VERDE)

    def valor_excel(valor: Any, tipo: Tipo) -> Any:
        if isinstance(valor, datetime):
            return timezone.localtime(valor).replace(tzinfo=None)
        if tipo == Tipo.PESOS:
            return float(valor)
        return valor

    def totales(etiqueta: str, sumas: dict[str, Decimal | int], fondo: str) -> None:
        fila = [valor_excel(sumas[c.clave], c.tipo) if c.clave in sumas else "" for c in columnas]
        fila[0] = etiqueta if fila[0] == "" else fila[0]
        poner(fila, fondo)

    filas_grupo: set[int] = set()
    for seccion in secciones(resultado):
        if seccion.titulo is not None:
            poner([f"{seccion.titulo}  ({len(seccion.filas)})"], VERDE_CLARO)
            filas_grupo.add(hoja.max_row)
        for fila in seccion.filas:
            poner([valor_excel(fila[c.clave], c.tipo) for c in columnas])
        if seccion.subtotales:
            totales("Subtotal", seccion.subtotales, GRIS)

    if resultado.totales:
        totales(f"Total ({len(resultado.filas)} registros)", resultado.totales, "D9E7E1")
        borde = Side(style="thin", color=VERDE)
        for celda in hoja[hoja.max_row]:
            celda.border = Border(top=borde)
    elif not resultado.filas:
        hoja.append(["No hay datos con esos filtros."])

    for indice, columna in enumerate(columnas, start=1):
        letra = get_column_letter(indice)
        # Los títulos de grupo ocupan varias columnas: no cuentan para el ancho.
        valores = [c.value for c in hoja[letra][fila_encabezado - 1 :] if c.row not in filas_grupo]
        largos = [len(v if isinstance(v, str) else texto(v, columna.tipo)) for v in valores]
        hoja.column_dimensions[letra].width = min(max([*largos, 8]) + 2, 50)
    hoja.freeze_panes = hoja.cell(fila_encabezado + 1, 1)
    hoja.sheet_view.showGridLines = False

    _hoja_graficas(libro, resultado)
    salida = BytesIO()
    libro.save(salida)
    return salida.getvalue()


def _hex(grafica: dict[str, Any], nombre: str, indice: int) -> str:
    if nombre == "Otros":
        return OTROS[1:]
    if grafica["estado"]:
        return ESTADOS.get(nombre, OTROS)[1:]
    return SERIES[indice % len(SERIES)][1:]


def _hoja_graficas(libro: Workbook, resultado: Resultado) -> None:
    """Una hoja con los datos de cada gráfica y su gráfica nativa de Excel al lado."""
    graficas = [g for g in graficas_de(resultado) if g["puntos"]]
    if not graficas:
        return
    hoja = libro.create_sheet("Gráficas")
    hoja.sheet_view.showGridLines = False
    hoja.column_dimensions["A"].width = 34
    for letra in "BCD":
        hoja.column_dimensions[letra].width = 15
    fila = 1
    for g in graficas:
        series = g["series"]
        puntos = g["puntos"]
        hoja.cell(fila, 1, g["titulo"]).font = Font(bold=True, size=12, color=VERDE)
        encabezado = fila + 1
        hoja.cell(encabezado, 1, "")
        for i, s in enumerate(series, start=2):
            celda = hoja.cell(encabezado, i, s["nombre"])
            celda.font = Font(bold=True, color="FFFFFF")
            celda.fill = PatternFill("solid", fgColor=VERDE)
        hoja.cell(encabezado, 1).fill = PatternFill("solid", fgColor=VERDE)
        for j, punto in enumerate(puntos, start=1):
            hoja.cell(encabezado + j, 1, punto["nombre"])
            for i, valor in enumerate(punto["valores"], start=2):
                celda = hoja.cell(encabezado + j, i, valor)
                if g["formato"] == "pesos":
                    celda.number_format = '"$" #,##0'
        ultima = encabezado + len(puntos)
        datos = Reference(
            hoja, min_col=2, max_col=1 + len(series), min_row=encabezado, max_row=ultima
        )
        nombres = Reference(hoja, min_col=1, min_row=encabezado + 1, max_row=ultima)

        if g["tipo"] in {"dona", "medidor"}:
            grafico = DoughnutChart(holeSize=58)
            grafico.add_data(datos, titles_from_data=True)
            grafico.set_categories(nombres)
            for j, punto in enumerate(puntos):
                porcion = DataPoint(idx=j)
                porcion.graphicalProperties.solidFill = _hex(g, punto["nombre"], j)
                porcion.graphicalProperties.line.solidFill = "FFFFFF"
                grafico.series[0].dPt.append(porcion)
            grafico.dataLabels = DataLabelList()
            grafico.dataLabels.showPercent = True
        else:
            grafico = BarChart()
            grafico.type = "col" if g["tipo"] == "columnas" else "bar"
            grafico.add_data(datos, titles_from_data=True)
            grafico.set_categories(nombres)
            grafico.gapWidth = 60
            if g["apilada"]:
                grafico.grouping = "stacked"
                grafico.overlap = 100
            if grafico.type == "bar":
                # Excel dibuja de abajo hacia arriba; así el primero queda arriba.
                grafico.x_axis.scaling.orientation = "maxMin"
            for i, serie in enumerate(grafico.series):
                serie.graphicalProperties.solidFill = _hex(g, series[i]["nombre"], i)
                serie.graphicalProperties.line.noFill = True
            if len(series) == 1:
                for j, punto in enumerate(puntos):
                    if g["estado"] or punto["nombre"] == "Otros":
                        barra = DataPoint(idx=j)
                        barra.graphicalProperties.solidFill = _hex(g, punto["nombre"], 0)
                        grafico.series[0].dPt.append(barra)
                grafico.legend = None
            grafico.x_axis.delete = False
            grafico.y_axis.delete = False
            grafico.y_axis.majorGridlines = None
            if g["formato"] == "pesos":
                grafico.y_axis.numFmt = '"$" #,##0'
        grafico.title = g["titulo"]
        grafico.width = 17
        grafico.height = 8
        hoja.add_chart(grafico, f"F{fila}")
        fila = max(ultima + 3, fila + 18)


# ---------------------------------------------------------------- PDF

PESOS_COLUMNA = {
    Tipo.TEXTO: 3.0,
    Tipo.NUMERO: 1.3,
    Tipo.PESOS: 1.9,
    Tipo.FECHA: 1.6,
    Tipo.FECHA_HORA: 2.1,
    Tipo.ESTADO: 1.6,
}


def _logo(institucion: Institucion) -> ImageReader | None:
    """El logo del colegio para el encabezado; si falta o no se puede leer, va sin logo."""
    if not institucion.logo:
        return None
    try:
        with institucion.logo.open("rb") as archivo:
            return ImageReader(BytesIO(archivo.read()))
    except (OSError, ValueError):
        return None


def a_pdf(resultado: Resultado) -> bytes:
    reporte = resultado.reporte
    institucion = Institucion.actual()
    logo = _logo(institucion)
    columnas = columnas_visibles(resultado)
    tamano = landscape(letter) if reporte.horizontal or len(columnas) > 6 else letter
    margen = 0.55 * inch
    salida = BytesIO()
    documento = SimpleDocTemplate(
        salida,
        pagesize=tamano,
        leftMargin=margen,
        rightMargin=margen,
        topMargin=1.15 * inch,
        bottomMargin=0.7 * inch,
        title=reporte.titulo,
        author=institucion.nombre,
    )

    celda = ParagraphStyle("celda", fontName="Helvetica", fontSize=8, leading=10)
    derecha = ParagraphStyle("derecha", parent=celda, alignment=2)
    encabezado = ParagraphStyle(
        "encabezado", parent=celda, fontName="Helvetica-Bold", textColor=colors.white
    )
    encabezado_derecha = ParagraphStyle("encabezado_derecha", parent=encabezado, alignment=2)
    negrita = ParagraphStyle("negrita", parent=celda, fontName="Helvetica-Bold")
    negrita_derecha = ParagraphStyle("negrita_derecha", parent=negrita, alignment=2)
    grupo = ParagraphStyle(
        "grupo", parent=negrita, fontSize=9, textColor=colors.HexColor(f"#{VERDE}")
    )

    def p(valor: str, estilo: ParagraphStyle) -> Paragraph:
        return Paragraph(valor.replace("&", "&amp;").replace("<", "&lt;"), estilo)

    def fila_totales(etiqueta: str, sumas: dict[str, Decimal | int]) -> list[Paragraph]:
        fila = []
        for indice, c in enumerate(columnas):
            if c.clave in sumas:
                fila.append(p(texto(sumas[c.clave], c.tipo), negrita_derecha))
            else:
                fila.append(p(etiqueta if indice == 0 else "", negrita))
        return fila

    datos: list[list[Any]] = [
        [p(c.titulo, encabezado_derecha if c.tipo in NUMERICOS else encabezado) for c in columnas]
    ]
    estilos: list[tuple[Any, ...]] = [
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor(f"#{VERDE}")),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("TOPPADDING", (0, 0), (-1, -1), 4),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
        ("LINEBELOW", (0, 1), (-1, -1), 0.25, colors.HexColor("#DDE3E0")),
    ]
    for seccion in secciones(resultado):
        if seccion.titulo is not None:
            datos.append([p(f"{seccion.titulo}  ({len(seccion.filas)})", grupo)])
            n = len(datos) - 1
            estilos += [
                ("SPAN", (0, n), (-1, n)),
                ("BACKGROUND", (0, n), (-1, n), colors.HexColor(f"#{VERDE_CLARO}")),
                ("TOPPADDING", (0, n), (-1, n), 6),
            ]
        for fila in seccion.filas:
            datos.append(
                [
                    p(texto(fila[c.clave], c.tipo), derecha if c.tipo in NUMERICOS else celda)
                    for c in columnas
                ]
            )
        if seccion.subtotales:
            datos.append(fila_totales("Subtotal", seccion.subtotales))
            n = len(datos) - 1
            estilos.append(("BACKGROUND", (0, n), (-1, n), colors.HexColor(f"#{GRIS}")))
    if resultado.totales:
        datos.append(fila_totales(f"Total ({len(resultado.filas)} registros)", resultado.totales))
        n = len(datos) - 1
        estilos += [
            ("LINEABOVE", (0, n), (-1, n), 1, colors.HexColor(f"#{VERDE}")),
            ("BACKGROUND", (0, n), (-1, n), colors.HexColor("#D9E7E1")),
        ]

    disponible = tamano[0] - 2 * margen
    pesos = [PESOS_COLUMNA[c.tipo] for c in columnas]
    anchos = [disponible * w / sum(pesos) for w in pesos]
    tabla = Table(datos, colWidths=anchos, repeatRows=1)
    tabla.setStyle(TableStyle(estilos))

    historia: list[Any] = []
    if reporte.nota:
        color = "#B45309" if reporte.ejemplo else "#555555"
        historia += [p(reporte.nota, ParagraphStyle("nota", parent=celda, textColor=color))]
        historia.append(Spacer(1, 8))
    historia += _resumen_pdf(resultado, disponible)
    historia.append(tabla if resultado.filas else p("No hay datos con esos filtros.", celda))

    def pagina(lienzo: Canvas, doc: SimpleDocTemplate) -> None:
        ancho, alto = tamano
        lienzo.saveState()
        lienzo.setFillColor(colors.HexColor(f"#{VERDE}"))
        lienzo.rect(0, alto - 0.18 * inch, ancho, 0.18 * inch, stroke=0, fill=1)
        lienzo.setFont("Helvetica-Bold", 9)
        lienzo.drawString(margen, alto - 0.5 * inch, institucion.nombre.upper())
        if logo:
            lado = 0.62 * inch
            lienzo.drawImage(
                logo,
                ancho - margen - lado,
                alto - 0.95 * inch,
                lado,
                lado,
                preserveAspectRatio=True,
                mask="auto",
            )
        lienzo.setFillColor(colors.black)
        lienzo.setFont("Helvetica-Bold", 15)
        lienzo.drawString(margen, alto - 0.75 * inch, reporte.titulo)
        lienzo.setFont("Helvetica", 8)
        lienzo.setFillColor(colors.HexColor("#555555"))
        lienzo.drawString(margen, alto - 0.93 * inch, _subtitulo(resultado))
        lienzo.drawRightString(ancho - margen, 0.42 * inch, f"Página {doc.page}")
        lienzo.drawString(margen, 0.42 * inch, "Almacén Escolar")
        if reporte.ejemplo:
            lienzo.setFillColor(colors.HexColor("#B45309"), alpha=0.08)
            lienzo.setFont("Helvetica-Bold", 64)
            lienzo.translate(ancho / 2, alto / 2)
            lienzo.rotate(30)
            lienzo.drawCentredString(0, 0, "DATOS DE EJEMPLO")
        lienzo.restoreState()

    documento.build(historia, onFirstPage=pagina, onLaterPages=pagina)
    return salida.getvalue()


def _resumen_pdf(resultado: Resultado, disponible: float) -> list[Any]:
    """Cifras clave y gráficas antes de la tabla, como en la pantalla."""
    reporte = resultado.reporte
    numero = ParagraphStyle(
        "cifra",
        fontName="Helvetica-Bold",
        fontSize=15,
        leading=18,
        textColor=colors.HexColor("#0F1F1A"),
    )
    nombre = ParagraphStyle(
        "cifra_nombre", fontName="Helvetica", fontSize=7.5, textColor=colors.HexColor("#5A6B66")
    )
    titulo = ParagraphStyle("grafica_titulo", fontName="Helvetica-Bold", fontSize=9, leading=12)

    cifras = [(f"{len(resultado.filas):,}".replace(",", "."), "Registros")]
    for c in reporte.columnas:
        if c.sumar and len(cifras) < 4:
            cifras.append((texto(resultado.totales[c.clave], c.tipo), c.titulo))
    celdas = [[Paragraph(v, numero), Paragraph(n, nombre)] for v, n in cifras]
    tarjetas = Table([celdas], colWidths=[disponible / len(celdas)] * len(celdas))
    tarjetas.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#EEF6F2")),
                ("LINEBEFORE", (1, 0), (-1, -1), 2, colors.white),
                ("LINEABOVE", (0, 0), (-1, 0), 2.5, colors.HexColor(f"#{VERDE}")),
                ("TOPPADDING", (0, 0), (-1, -1), 7),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 7),
                ("LEFTPADDING", (0, 0), (-1, -1), 10),
            ]
        )
    )
    salida: list[Any] = [tarjetas, Spacer(1, 12)]

    graficas = [g for g in graficas_de(resultado) if any(any(p["valores"]) for p in g["puntos"])]
    if not graficas:
        return salida
    por_fila = 3 if len(graficas) == 3 and disponible > 9 * inch else 2
    ancho = disponible / por_fila
    celdas = [
        [Paragraph(g["titulo"], titulo), dibujo_de(g, ancho - 14, 1.85 * inch)] for g in graficas
    ]
    filas = [celdas[i : i + por_fila] for i in range(0, len(celdas), por_fila)]
    filas[-1] += [""] * (por_fila - len(filas[-1]))
    tabla = Table(filas, colWidths=[ancho] * por_fila)
    tabla.setStyle(
        TableStyle(
            [
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("BOX", (0, 0), (-1, -1), 0.4, colors.HexColor("#DDE3E0")),
                ("INNERGRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#DDE3E0")),
                ("TOPPADDING", (0, 0), (-1, -1), 8),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
            ]
        )
    )
    return [*salida, tabla, Spacer(1, 14)]

"""Las gráficas del reporte dibujadas para el PDF, con los mismos colores de la pantalla."""

from typing import Any

from reportlab.graphics.charts.barcharts import HorizontalBarChart, VerticalBarChart
from reportlab.graphics.charts.doughnut import Doughnut
from reportlab.graphics.shapes import Drawing, Rect, String, Wedge
from reportlab.lib import colors

SERIES = ["#2a78d6", "#eb6834", "#1baf7a", "#eda100", "#e87ba4"]
OTROS = "#a9b4b0"
PISTA = "#e6ece9"
TINTA = "#0f1f1a"
TENUE = "#5a6b66"
ESTADOS = {
    "Bueno": "#16834b",
    "Buenos": "#16834b",
    "Regular": "#d9930d",
    "Regulares": "#d9930d",
    "Dañado": "#c0362c",
    "Dañados": "#c0362c",
    "Paz y salvo": "#16834b",
    "Pendiente": "#d9930d",
    "Agotado": "#c0362c",
    "Bajo el mínimo": "#d9930d",
    "En el mínimo": "#2a62c9",
}


def color(grafica: dict[str, Any], nombre: str, indice: int) -> colors.Color:
    if nombre == "Otros":
        return colors.HexColor(OTROS)
    if grafica["estado"]:
        return colors.HexColor(ESTADOS.get(nombre, OTROS))
    return colors.HexColor(SERIES[indice % len(SERIES)])


def corto(valor: float, formato: str) -> str:
    if formato != "pesos":
        return f"{valor:,.0f}".replace(",", ".")
    if abs(valor) >= 1_000_000:
        return f"$ {valor / 1_000_000:,.1f} M".replace(".", ",")
    if abs(valor) >= 1_000:
        return f"$ {valor / 1_000:,.0f} mil".replace(",", ".")
    return f"$ {valor:,.0f}".replace(",", ".")


def _recortar(texto: str, largo: int) -> str:
    return texto if len(texto) <= largo else texto[: largo - 1] + "…"


def _leyenda(
    dibujo: Drawing, items: list[tuple[str, colors.Color, str]], x: float, y: float
) -> None:
    for i, (nombre, relleno, valor) in enumerate(items):
        fila = y - i * 14
        dibujo.add(Rect(x, fila, 8, 8, fillColor=relleno, strokeColor=None, rx=2, ry=2))
        dibujo.add(
            String(x + 13, fila + 1, _recortar(nombre, 24), fontName="Helvetica", fontSize=7.5)
        )
        dibujo.add(
            String(
                x + 150, fila + 1, valor, fontName="Helvetica-Bold", fontSize=7.5, textAnchor="end"
            )
        )


def _dona(grafica: dict[str, Any], ancho: float, alto: float) -> Drawing:
    dibujo = Drawing(ancho, alto)
    puntos = [(p["nombre"], p["valores"][0]) for p in grafica["puntos"] if p["valores"][0]]
    total = sum(v for _, v in puntos) or 1
    lado = min(alto - 10, ancho * 0.42)
    dona = Doughnut()
    dona.x, dona.y, dona.width, dona.height = 6, (alto - lado) / 2, lado, lado
    dona.data = [v for _, v in puntos]
    dona.labels = None
    dona.innerRadiusFraction = 0.62
    dona.slices.strokeColor = colors.white
    dona.slices.strokeWidth = 1.5
    for i, (nombre, _) in enumerate(puntos):
        dona.slices[i].fillColor = color(grafica, nombre, i)
    dibujo.add(dona)
    centro_x, centro_y = 6 + lado / 2, alto / 2
    dibujo.add(
        String(
            centro_x,
            centro_y - 2,
            corto(total, grafica["formato"]),
            fontName="Helvetica-Bold",
            fontSize=11,
            textAnchor="middle",
        )
    )
    items = [
        (n, color(grafica, n, i), f"{corto(v, grafica['formato'])}  {round(v / total * 100)}%")
        for i, (n, v) in enumerate(puntos)
    ]
    _leyenda(dibujo, items, lado + 22, alto / 2 + len(items) * 7 - 8)
    return dibujo


def _medidor(grafica: dict[str, Any], ancho: float, alto: float) -> Drawing:
    dibujo = Drawing(ancho, alto)
    total = sum(p["valores"][0] for p in grafica["puntos"]) or 1
    parte = sum(p["valores"][0] for p in grafica["puntos"] if p["nombre"] == grafica["destacar"])
    proporcion = parte / total
    radio = min(ancho / 2 - 10, alto - 30)
    cx, cy = ancho / 2, 22
    relleno = color(grafica, grafica["destacar"] or "", 0)
    dibujo.add(
        Wedge(
            cx,
            cy,
            radio,
            0,
            180,
            radius1=radio * 0.72,
            fillColor=colors.HexColor(PISTA),
            strokeColor=None,
        )
    )
    if proporcion:
        dibujo.add(
            Wedge(
                cx,
                cy,
                radio,
                180 - 180 * proporcion,
                180,
                radius1=radio * 0.72,
                fillColor=relleno,
                strokeColor=None,
            )
        )
    dibujo.add(
        String(
            cx,
            cy + 4,
            f"{round(proporcion * 100)}%",
            fontName="Helvetica-Bold",
            fontSize=20,
            textAnchor="middle",
        )
    )
    formato = grafica["formato"]
    unidad = grafica["series"][0]["nombre"].lower()
    detalle = f"{corto(parte, formato)} de {corto(total, formato)} {unidad}"
    dibujo.add(
        String(
            cx,
            cy - 12,
            detalle,
            fontName="Helvetica",
            fontSize=7.5,
            fillColor=colors.HexColor(TENUE),
            textAnchor="middle",
        )
    )
    return dibujo


def _barras(grafica: dict[str, Any], ancho: float, alto: float, vertical: bool) -> Drawing:
    dibujo = Drawing(ancho, alto)
    puntos = grafica["puntos"][::-1] if not vertical else grafica["puntos"]
    series = grafica["series"]
    varias = len(series) > 1
    arriba = 14 if varias else 0
    grafico = VerticalBarChart() if vertical else HorizontalBarChart()
    etiquetas = 0 if vertical else min(ancho * 0.36, 120)
    grafico.x = 34 if vertical else etiquetas + 4
    grafico.y = 22 if vertical else 14
    grafico.width = ancho - grafico.x - (8 if vertical else 34)
    grafico.height = alto - grafico.y - 8 - arriba
    grafico.data = [tuple(p["valores"][i] for p in puntos) for i in range(len(series))]
    grafico.categoryAxis.categoryNames = [
        _recortar(p["nombre"], 10 if vertical else 26) for p in puntos
    ]
    grafico.categoryAxis.labels.fontName = "Helvetica"
    grafico.categoryAxis.labels.fontSize = 6.5 if vertical else 7
    grafico.categoryAxis.labels.fillColor = colors.HexColor(TENUE if vertical else TINTA)
    grafico.categoryAxis.strokeColor = colors.HexColor("#c9d3cf")
    grafico.categoryAxis.visibleTicks = 0
    if not vertical:
        grafico.categoryAxis.labels.boxAnchor = "e"
        grafico.categoryAxis.labels.dx = -4
    grafico.valueAxis.valueMin = 0
    grafico.valueAxis.maximumTicks = 5 if vertical else 4
    grafico.valueAxis.labels.fontName = "Helvetica"
    grafico.valueAxis.labels.fontSize = 6
    grafico.valueAxis.labels.fillColor = colors.HexColor(TENUE)
    grafico.valueAxis.labelTextFormat = lambda v: corto(v, grafica["formato"])
    grafico.valueAxis.visibleGrid = 1
    grafico.valueAxis.gridStrokeColor = colors.HexColor("#e3e9e6")
    grafico.valueAxis.gridStrokeWidth = 0.4
    grafico.valueAxis.strokeColor = None
    grafico.valueAxis.visibleTicks = 0
    grafico.bars.strokeColor = None
    grafico.barSpacing = 1
    grafico.groupSpacing = 5 if vertical else 4
    if grafica["apilada"]:
        grafico.categoryAxis.style = "stacked"
    if varias:
        for i, s in enumerate(series):
            grafico.bars[i].fillColor = color(grafica, s["nombre"], i)
    else:
        for j, p in enumerate(puntos):
            grafico.bars[(0, j)].fillColor = (
                color(grafica, p["nombre"], 0)
                if grafica["estado"] or p["nombre"] == "Otros"
                else colors.HexColor("#0f8f6a" if vertical else SERIES[0])
            )
        grafico.barLabelFormat = lambda v: corto(v, grafica["formato"])
        grafico.barLabels.fontName = "Helvetica-Bold"
        grafico.barLabels.fontSize = 6.5
        grafico.barLabels.boxAnchor = "s" if vertical else "w"
        grafico.barLabels.dx = 0 if vertical else 3
        grafico.barLabels.dy = 2 if vertical else 0
    dibujo.add(grafico)
    if varias:
        x = grafico.x
        for i, s in enumerate(series):
            dibujo.add(
                Rect(x, alto - 9, 8, 8, fillColor=color(grafica, s["nombre"], i), strokeColor=None)
            )
            dibujo.add(String(x + 11, alto - 8, s["nombre"], fontName="Helvetica", fontSize=7))
            x += 18 + len(s["nombre"]) * 4
    return dibujo


def dibujo_de(grafica: dict[str, Any], ancho: float, alto: float) -> Drawing:
    """Mapa de árbol y barras van como barras; en papel se leen mejor."""
    tipo = grafica["tipo"]
    if tipo == "dona":
        return _dona(grafica, ancho, alto)
    if tipo == "medidor":
        return _medidor(grafica, ancho, alto)
    return _barras(grafica, ancho, alto, vertical=tipo == "columnas")

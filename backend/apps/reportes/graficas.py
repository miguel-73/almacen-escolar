"""Convierte las filas de un reporte en los puntos de sus gráficas."""

from collections import defaultdict
from datetime import date
from decimal import Decimal
from typing import Any

from .catalogo import Grafica, Reporte, Resultado, Tipo, TipoGrafica

MESES = ["ene", "feb", "mar", "abr", "may", "jun", "jul", "ago", "sep", "oct", "nov", "dic"]

# Los estados van siempre en este orden, no por tamaño, para que el color no salte.
ORDEN_ESTADOS = [
    "Bueno",
    "Regular",
    "Dañado",
    "Paz y salvo",
    "Pendiente",
    "Agotado",
    "Bajo el mínimo",
    "En el mínimo",
]


def _numero(valor: Any) -> float:
    return float(valor) if isinstance(valor, Decimal) else valor


def _categoria(grafica: Grafica, valor: Any) -> str:
    if grafica.por_mes and isinstance(valor, date):
        return f"{valor:%Y-%m}"
    return str(valor) if valor not in (None, "") else "Sin dato"


def _mes(clave: str) -> str:
    anio, mes = clave.split("-")
    return f"{MESES[int(mes) - 1]} {anio}"


def calcular(grafica: Grafica, reporte: Reporte, filas: list[dict[str, Any]]) -> dict[str, Any]:
    columnas = {c.clave: c for c in reporte.columnas}
    pesos = any(columnas[v].tipo == Tipo.PESOS for v in grafica.valores)

    if grafica.por is None:
        # Cada columna sumada es una porción (por ejemplo buenos, regulares, dañados).
        series = [{"clave": "total", "nombre": grafica.unidad}]
        puntos = [
            {"nombre": columnas[v].titulo, "valores": [sum(_numero(f[v]) for f in filas)]}
            for v in grafica.valores
        ]
    else:
        claves = grafica.valores or ("__cuenta",)
        series = [
            {"clave": v, "nombre": columnas[v].titulo if v in columnas else grafica.unidad}
            for v in claves
        ]
        sumas: dict[str, list[float]] = defaultdict(lambda: [0] * len(claves))
        for fila in filas:
            acumulado = sumas[_categoria(grafica, fila[grafica.por])]
            for i, v in enumerate(claves):
                acumulado[i] += 1 if v == "__cuenta" else _numero(fila[v])
        puntos = [{"nombre": n, "valores": v} for n, v in sumas.items() if any(v)]

    if grafica.por_mes:
        puntos.sort(key=lambda p: p["nombre"])
        for p in puntos:
            p["nombre"] = _mes(p["nombre"])
    elif grafica.estado:
        orden = {n: i for i, n in enumerate(ORDEN_ESTADOS)}
        puntos.sort(key=lambda p: orden.get(p["nombre"], len(orden)))
    elif grafica.por is not None:
        puntos.sort(key=lambda p: -sum(p["valores"]))
        if len(puntos) > grafica.maximo:
            # Lo que no cabe se junta en "Otros" en vez de inventar más colores.
            resto = puntos[grafica.maximo - 1 :]
            otros = [sum(p["valores"][i] for p in resto) for i in range(len(series))]
            puntos = [*puntos[: grafica.maximo - 1], {"nombre": "Otros", "valores": otros}]

    return {
        "titulo": grafica.titulo,
        "tipo": grafica.tipo,
        "formato": "pesos" if pesos else "numero",
        "estado": grafica.estado,
        "apilada": grafica.apilada and grafica.tipo == TipoGrafica.BARRAS,
        "filtro": grafica.filtro,
        "destacar": grafica.destacar,
        "series": series,
        "puntos": puntos,
    }


def graficas_de(resultado: Resultado) -> list[dict[str, Any]]:
    reporte = resultado.reporte
    return [calcular(g, reporte, resultado.filas) for g in reporte.graficas]

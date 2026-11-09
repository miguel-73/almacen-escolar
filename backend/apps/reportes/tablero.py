"""Lo que muestra el tablero de inicio: cifras, alertas del día, gráficas y actividad reciente.

Las gráficas tienen la misma forma que las de los reportes para usar el mismo componente.
"""

from datetime import date
from decimal import Decimal
from typing import Any

from django.db.models import Count, Q, Sum
from django.db.models.functions import TruncMonth
from django.utils import timezone

from apps.consumibles.selectors import resumen_consumibles
from apps.inventario.models import Bien, Entrada, Movimiento
from apps.mantenimientos.selectors import resumen_mantenimientos
from apps.prestamos.models import Prestamo, PrestamoItem

from .graficas import MESES

MESES_ATRAS = 6


def _grafica(
    titulo: str,
    tipo: str,
    puntos: list[tuple[str, float]],
    unidad: str,
    *,
    pesos: bool = False,
    estado: bool = False,
    destacar: str | None = None,
) -> dict[str, Any]:
    return {
        "titulo": titulo,
        "tipo": tipo,
        "formato": "pesos" if pesos else "numero",
        "estado": estado,
        "apilada": False,
        "filtro": None,
        "destacar": destacar,
        "series": [{"clave": "total", "nombre": unidad}],
        "puntos": [{"nombre": n, "valores": [v]} for n, v in puntos],
    }


def _ultimos_meses(hoy: date) -> list[date]:
    """Primer día de cada uno de los últimos meses, del más viejo al actual."""
    meses = []
    anio, mes = hoy.year, hoy.month
    for _ in range(MESES_ATRAS):
        meses.append(date(anio, mes, 1))
        anio, mes = (anio, mes - 1) if mes > 1 else (anio - 1, 12)
    return meses[::-1]


def _por_mes(conteos: dict[date, float], meses: list[date]) -> list[tuple[str, float]]:
    """Todos los meses aparecen, aunque no haya movimiento (se ven como cero)."""
    return [(f"{MESES[m.month - 1]} {m:%y}", conteos.get(m, 0)) for m in meses]


def _bienes(cantidad: int) -> str:
    return "bien" if cantidad == 1 else "bienes"


def _solicitudes(cantidad: int) -> str:
    return "solicitud" if cantidad == 1 else "solicitudes"


def _nombre(usuario) -> str:
    return usuario.get_full_name() or usuario.get_username() if usuario else ""


def datos_tablero(*, solicitante_id: int | None = None) -> dict[str, Any]:
    """`solicitante_id` limita las alertas de préstamos a las de esa persona (un docente)."""
    ahora = timezone.now()
    hoy = timezone.localdate()
    bienes = Bien.objects.filter(activo=True)
    totales = bienes.aggregate(total=Count("id"), valor=Sum("valor"))
    por_estado = dict(bienes.values_list("estado").annotate(total=Count("id")))
    abiertos_items = PrestamoItem.objects.filter(devuelto_en__isnull=True)
    abiertos = Prestamo.objects.filter(items__devuelto_en__isnull=True).distinct()
    if solicitante_id:
        abiertos = abiertos.filter(solicitante_id=solicitante_id)
    vencidos = abiertos.filter(fecha_limite__lt=ahora)
    vencen_hoy = abiertos.filter(fecha_limite__gte=ahora, fecha_limite__date=hoy)

    alertas: list[dict[str, Any]] = []
    for p in (
        vencidos.select_related("solicitante")
        .annotate(pendientes=Count("items", filter=Q(items__devuelto_en__isnull=True)))
        .order_by("fecha_limite")[:4]
    ):
        dias = (ahora - p.fecha_limite).days
        alertas.append(
            {
                "tono": "peligro",
                "titulo": f"{_nombre(p.solicitante)} debe {p.pendientes} "
                f"{'bien' if p.pendientes == 1 else 'bienes'}",
                "detalle": "Venció hoy"
                if dias == 0
                else f"Venció hace {dias} {'día' if dias == 1 else 'días'}",
                "enlace": f"/prestamos/{p.id}",
            }
        )
    for p in vencen_hoy.select_related("solicitante")[:3]:
        alertas.append(
            {
                "tono": "aviso",
                "titulo": f"{_nombre(p.solicitante)} devuelve hoy",
                "detalle": f"Antes de las {timezone.localtime(p.fecha_limite):%H:%M}",
                "enlace": f"/prestamos/{p.id}",
            }
        )
    danados = por_estado.get(Bien.Estado.DANADO, 0)
    if danados:
        alertas.append(
            {
                "tono": "aviso",
                "titulo": f"{danados} {'bien dañado' if danados == 1 else 'bienes dañados'}",
                "detalle": "Revisar si van a mantenimiento o a baja",
                "enlace": "/reportes/inventario_ubicacion?estado=danado",
            }
        )
    sin_responsable = bienes.filter(responsable__isnull=True).count()
    if sin_responsable:
        alertas.append(
            {
                "tono": "info",
                "titulo": f"{sin_responsable} {_bienes(sin_responsable)} sin responsable",
                "detalle": "Asígnelos antes del cierre de año",
                "enlace": "/reportes/bienes_responsable?incluir_sin_responsable=true",
            }
        )

    consumibles = resumen_consumibles(solicitante_id=solicitante_id)
    if consumibles["por_pedir"]:
        cuantos = consumibles["por_pedir"]
        agotados = consumibles["agotados"]
        alertas.append(
            {
                "tono": "aviso",
                "titulo": f"{cuantos} {'consumible' if cuantos == 1 else 'consumibles'} por pedir",
                "detalle": f"{agotados} agotados" if agotados else "En el mínimo o por debajo",
                "enlace": "/consumibles?estado=por_pedir",
            }
        )
    if consumibles["solicitudes_pendientes"]:
        cuantas = consumibles["solicitudes_pendientes"]
        alertas.append(
            {
                "tono": "info",
                "titulo": f"{cuantas} {_solicitudes(cuantas)} de consumibles",
                "detalle": "Por despachar"
                if not solicitante_id
                else "Esperando respuesta del almacén",
                "enlace": "/consumibles?vista=solicitudes",
            }
        )

    taller = resumen_mantenimientos()
    if taller["atrasados"]:
        cuantos = taller["atrasados"]
        alertas.append(
            {
                "tono": "aviso",
                "titulo": f"{cuantos} mantenimiento{'' if cuantos == 1 else 's'} "
                f"atrasado{'' if cuantos == 1 else 's'}",
                "detalle": "Programados para una fecha que ya pasó",
                "enlace": "/mantenimientos?estado=atrasados",
            }
        )
    if taller["en_curso"]:
        cuantos = taller["en_curso"]
        alertas.append(
            {
                "tono": "info",
                "titulo": f"{cuantos} {'equipo' if cuantos == 1 else 'equipos'} en mantenimiento",
                "detalle": "No se pueden prestar hasta que salgan",
                "enlace": "/mantenimientos?estado=en_curso",
            }
        )

    meses = _ultimos_meses(hoy)
    desde = meses[0]
    entradas = dict(
        Entrada.objects.filter(fecha__gte=desde)
        .annotate(mes=TruncMonth("fecha"))
        .values("mes")
        .annotate(valor=Sum("bienes__valor"))
        .values_list("mes", "valor")
    )
    prestamos = dict(
        Prestamo.objects.filter(fecha_prestamo__date__gte=desde)
        .annotate(mes=TruncMonth("fecha_prestamo"))
        .values("mes")
        .annotate(total=Count("id"))
        .values_list("mes", "total")
    )
    prestamos = {(m.date() if hasattr(m, "date") else m): v for m, v in prestamos.items()}
    por_categoria = list(
        bienes.values_list("categoria__nombre").annotate(total=Count("id")).order_by("-total")[:6]
    )

    actividad = [
        {
            "tipo": m.tipo,
            "texto": f"{m.get_tipo_display()} · {m.bien.nombre}",
            "codigo": m.bien.codigo,
            "persona": _nombre(m.usuario),
            "fecha": m.fecha,
        }
        for m in Movimiento.objects.select_related("bien", "usuario").order_by("-fecha", "-id")[:7]
    ]

    return {
        "cifras": {
            "bienes": totales["total"],
            "valor": totales["valor"] or Decimal("0"),
            "prestados": abiertos_items.count(),
            "prestamos_abiertos": abiertos.count(),
            "vencidos": vencidos.count(),
            "buen_estado": round(
                por_estado.get(Bien.Estado.BUENO, 0) / (totales["total"] or 1) * 100
            ),
        },
        "alertas": alertas,
        "graficas": [
            _grafica(
                "Inventario en buen estado",
                "medidor",
                [(str(n), por_estado.get(v, 0)) for v, n in Bien.Estado.choices],
                "Bienes",
                estado=True,
                destacar="Bueno",
            ),
            _grafica(
                "Valor recibido por mes",
                "columnas",
                _por_mes({k: float(v or 0) for k, v in entradas.items()}, meses),
                "Valor",
                pesos=True,
            ),
            _grafica("Préstamos por mes", "columnas", _por_mes(prestamos, meses), "Préstamos"),
            _grafica("Bienes por categoría", "barras", por_categoria, "Bienes"),
        ],
        "actividad": actividad,
    }

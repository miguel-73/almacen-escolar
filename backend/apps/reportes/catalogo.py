"""Catálogo de reportes: columnas, filtros y de dónde salen los datos de cada uno.

Agregar un reporte es agregar una entrada a `REPORTES`. La pantalla, el Excel y el PDF
se arman solos a partir de esta definición.
"""

import unicodedata
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from datetime import date, datetime
from decimal import Decimal, InvalidOperation
from enum import StrEnum
from typing import Any

from django.contrib.auth import get_user_model
from django.utils import timezone

from apps.bajas.models import Baja
from apps.consumibles.models import Consumible
from apps.core.exceptions import ReglaDeNegocio
from apps.inventario.models import Bien, Categoria, Entrada, Marca, Sede, Ubicacion
from apps.mantenimientos.models import Mantenimiento
from apps.usuarios.roles import nombre_rol
from apps.usuarios.selectors import roles_listar

from . import selectors


class Tipo(StrEnum):
    TEXTO = "texto"
    NUMERO = "numero"
    PESOS = "pesos"
    FECHA = "fecha"
    FECHA_HORA = "fecha_hora"
    ESTADO = "estado"


class TipoFiltro(StrEnum):
    OPCION = "opcion"
    FECHA = "fecha"
    CASILLA = "casilla"
    TEXTO = "texto"
    NUMERO = "numero"


@dataclass(frozen=True)
class Columna:
    clave: str
    titulo: str
    tipo: Tipo = Tipo.TEXTO
    sumar: bool = False


@dataclass(frozen=True)
class Filtro:
    """Un filtro del reporte.

    Sin `columna`, el valor va como argumento al selector (filtra en la base de datos).
    Con `columna`, se aplica sobre las filas ya armadas: igualdad para opciones y
    `comparar` (">=" o "<=") para números. Un filtro de texto sin columna busca en
    todas las columnas de texto del reporte.
    """

    clave: str
    titulo: str
    tipo: TipoFiltro = TipoFiltro.OPCION
    opciones: Callable[[], list[tuple[str, str]]] | None = None
    entero: bool = False
    columna: str | None = None
    comparar: str = "="


class TipoGrafica(StrEnum):
    DONA = "dona"
    BARRAS = "barras"
    COLUMNAS = "columnas"
    MEDIDOR = "medidor"
    ARBOL = "arbol"


@dataclass(frozen=True)
class Grafica:
    """Una gráfica que se calcula con las mismas filas del reporte.

    `por` da las categorías; `valores` son las columnas que se suman (vacío = contar filas).
    Sin `por`, cada columna de `valores` es una categoría (por ejemplo buenos/regulares/dañados).
    `filtro` es el filtro del reporte que se aplica al hacer clic en una categoría.
    `destacar` es la categoría cuyo porcentaje muestra el medidor.
    """

    titulo: str
    tipo: TipoGrafica
    por: str | None = None
    valores: tuple[str, ...] = ()
    unidad: str = "Registros"
    por_mes: bool = False
    estado: bool = False
    apilada: bool = False
    maximo: int = 8
    filtro: str | None = None
    destacar: str | None = None


@dataclass(frozen=True)
class Reporte:
    clave: str
    titulo: str
    descripcion: str
    columnas: tuple[Columna, ...]
    generar: Callable[..., list[dict[str, Any]]]
    filtros: tuple[Filtro, ...] = ()
    agrupar_por: str | None = None
    ejemplo: bool = False
    nota: str = ""
    horizontal: bool = False
    graficas: tuple[Grafica, ...] = ()


def _sedes() -> list[tuple[str, str]]:
    return [(str(s.id), s.nombre) for s in Sede.objects.filter(activo=True)]


def _ubicaciones() -> list[tuple[str, str]]:
    ubicaciones = Ubicacion.objects.filter(activo=True).select_related("sede")
    return [(str(u.id), f"{u.sede.nombre} · {u.nombre}") for u in ubicaciones]


def _categorias() -> list[tuple[str, str]]:
    return [(str(c.id), c.nombre) for c in Categoria.objects.filter(activo=True)]


def _estados() -> list[tuple[str, str]]:
    return [(str(v), str(n)) for v, n in Bien.Estado.choices]


def _tipos_entrada() -> list[tuple[str, str]]:
    return [(str(v), str(n)) for v, n in Entrada.Tipo.choices]


def _personas() -> list[tuple[str, str]]:
    personas = get_user_model().objects.filter(is_active=True).order_by("first_name", "last_name")
    return [(str(p.id), p.get_full_name() or p.get_username()) for p in personas]


def _marcas() -> list[tuple[str, str]]:
    return [(str(m.id), m.nombre) for m in Marca.objects.filter(activo=True)]


def _iguales(*nombres: str) -> Callable[[], list[tuple[str, str]]]:
    """Opciones fijas cuyo valor es el mismo texto que se ve en la fila."""
    return lambda: [(n, n) for n in nombres]


def _motivos_baja() -> list[tuple[str, str]]:
    return [(str(v), str(n)) for v, n in Baja.Motivo.choices]


def _tipos_mantenimiento() -> list[tuple[str, str]]:
    return [(str(v), str(n)) for v, n in Mantenimiento.Tipo.choices]


def _estados_mantenimiento() -> list[tuple[str, str]]:
    return [(str(v), str(n)) for v, n in Mantenimiento.Estado.choices]


def _grupos_consumibles() -> list[tuple[str, str]]:
    return [(str(v), str(n)) for v, n in Consumible.Grupo.choices]


def _ubicaciones_consumibles() -> list[tuple[str, str]]:
    ubicaciones = (
        Ubicacion.objects.filter(consumibles__activo=True).select_related("sede").distinct()
    )
    return sorted({(str(u), str(u)) for u in ubicaciones})


_BUSCAR = Filtro("q", "Buscar", TipoFiltro.TEXTO)
_SEDE = Filtro("sede", "Sede", opciones=_sedes, entero=True)
_UBICACION = Filtro("ubicacion", "Ubicación", opciones=_ubicaciones, entero=True)
_CATEGORIA = Filtro("categoria", "Categoría", opciones=_categorias, entero=True)
_ESTADO = Filtro("estado", "Estado", opciones=_estados)
_RESPONSABLE = Filtro("responsable", "Responsable", opciones=_personas, entero=True)
_INGRESO = (
    Filtro("desde", "Ingresó desde", TipoFiltro.FECHA),
    Filtro("hasta", "Ingresó hasta", TipoFiltro.FECHA),
)


def _ROLES() -> list[tuple[str, str]]:
    nombres = [nombre_rol(g) for g in roles_listar()]
    return [(n, n) for n in [*nombres, "Administrador del sistema", "Sin rol"]]


REPORTES: dict[str, Reporte] = {
    r.clave: r
    for r in (
        Reporte(
            clave="inventario_ubicacion",
            titulo="Inventario por ubicación",
            descripcion="Todos los bienes de cada sala, bodega o laboratorio, con su valor.",
            columnas=(
                Columna("ubicacion", "Ubicación"),
                Columna("codigo", "Código"),
                Columna("bien", "Bien"),
                Columna("categoria", "Categoría"),
                Columna("marca_modelo", "Marca y modelo"),
                Columna("serial", "Serial"),
                Columna("estado", "Estado", Tipo.ESTADO),
                Columna("responsable", "Responsable"),
                Columna("valor", "Valor", Tipo.PESOS, sumar=True),
            ),
            filtros=(
                _BUSCAR,
                _SEDE,
                _UBICACION,
                _CATEGORIA,
                _ESTADO,
                _RESPONSABLE,
                Filtro("marca", "Marca", opciones=_marcas, entero=True),
                *_INGRESO,
                Filtro(
                    "valor_min", "Valor desde", TipoFiltro.NUMERO, columna="valor", comparar=">="
                ),
                Filtro(
                    "valor_max", "Valor hasta", TipoFiltro.NUMERO, columna="valor", comparar="<="
                ),
            ),
            generar=selectors.inventario_por_ubicacion,
            graficas=(
                Grafica(
                    "Bienes en buen estado",
                    TipoGrafica.MEDIDOR,
                    por="estado",
                    unidad="Bienes",
                    estado=True,
                    destacar="Bueno",
                    filtro="estado",
                ),
                Grafica(
                    "Bienes por categoría",
                    TipoGrafica.BARRAS,
                    por="categoria",
                    unidad="Bienes",
                    filtro="categoria",
                ),
                Grafica(
                    "Valor por ubicación",
                    TipoGrafica.ARBOL,
                    por="ubicacion",
                    valores=("valor",),
                    filtro="ubicacion",
                    maximo=10,
                ),
            ),
            agrupar_por="ubicacion",
            horizontal=True,
        ),
        Reporte(
            clave="bienes_responsable",
            titulo="Bienes por responsable",
            descripcion="Lo que tiene a cargo cada persona. Sirve para entregas de fin de año.",
            columnas=(
                Columna("responsable", "Responsable"),
                Columna("codigo", "Código"),
                Columna("bien", "Bien"),
                Columna("categoria", "Categoría"),
                Columna("ubicacion", "Ubicación"),
                Columna("estado", "Estado", Tipo.ESTADO),
                Columna("valor", "Valor", Tipo.PESOS, sumar=True),
            ),
            filtros=(
                _BUSCAR,
                _RESPONSABLE,
                _SEDE,
                _CATEGORIA,
                _ESTADO,
                Filtro(
                    "incluir_sin_responsable", "Incluir bienes sin responsable", TipoFiltro.CASILLA
                ),
            ),
            generar=selectors.bienes_por_responsable,
            graficas=(
                Grafica(
                    "Bienes a cargo por persona",
                    TipoGrafica.BARRAS,
                    por="responsable",
                    unidad="Bienes",
                    filtro="responsable",
                ),
                Grafica(
                    "Valor a cargo",
                    TipoGrafica.ARBOL,
                    por="responsable",
                    valores=("valor",),
                    filtro="responsable",
                ),
            ),
            agrupar_por="responsable",
        ),
        Reporte(
            clave="prestamos_vencidos",
            titulo="Préstamos vencidos",
            descripcion="Bienes que no se han devuelto y ya pasaron la fecha límite.",
            columnas=(
                Columna("solicitante", "Solicitante"),
                Columna("prestamo", "Préstamo"),
                Columna("codigo", "Código"),
                Columna("bien", "Bien"),
                Columna("piezas", "Piezas", Tipo.NUMERO),
                Columna("fecha_prestamo", "Prestado", Tipo.FECHA_HORA),
                Columna("fecha_limite", "Debía volver", Tipo.FECHA_HORA),
                Columna("dias_retraso", "Días de retraso", Tipo.NUMERO),
            ),
            filtros=(
                _BUSCAR,
                Filtro("solicitante", "Solicitante", opciones=_personas, entero=True),
                Filtro("desde", "Venció desde", TipoFiltro.FECHA),
                Filtro("hasta", "Venció hasta", TipoFiltro.FECHA),
                Filtro(
                    "dias_min",
                    "Mínimo de días de retraso",
                    TipoFiltro.NUMERO,
                    columna="dias_retraso",
                    comparar=">=",
                ),
            ),
            generar=selectors.prestamos_vencidos,
            graficas=(
                Grafica(
                    "Bienes vencidos por persona",
                    TipoGrafica.BARRAS,
                    por="solicitante",
                    unidad="Bienes",
                    filtro="solicitante",
                ),
                Grafica("Qué se debe", TipoGrafica.DONA, por="bien", unidad="Bienes", maximo=5),
            ),
            agrupar_por="solicitante",
        ),
        Reporte(
            clave="paz_y_salvo",
            titulo="Paz y salvo",
            descripcion="Quién está a paz y salvo y quién debe préstamos. Para cierre de año.",
            columnas=(
                Columna("persona", "Persona"),
                Columna("usuario", "Usuario"),
                Columna("rol", "Rol"),
                Columna("bienes_a_cargo", "Bienes a cargo", Tipo.NUMERO, sumar=True),
                Columna("prestamos_pendientes", "Sin devolver", Tipo.NUMERO, sumar=True),
                Columna("vencidos", "Vencidos", Tipo.NUMERO, sumar=True),
                Columna("estado", "Estado", Tipo.ESTADO),
            ),
            filtros=(
                _BUSCAR,
                Filtro("rol", "Rol", opciones=_ROLES, columna="rol"),
                Filtro(
                    "estado",
                    "Estado",
                    opciones=_iguales("Paz y salvo", "Pendiente"),
                    columna="estado",
                ),
                Filtro(
                    "con_bienes",
                    "Bienes a cargo desde",
                    TipoFiltro.NUMERO,
                    columna="bienes_a_cargo",
                    comparar=">=",
                ),
            ),
            generar=selectors.paz_y_salvo,
            graficas=(
                Grafica(
                    "A paz y salvo",
                    TipoGrafica.MEDIDOR,
                    por="estado",
                    unidad="Personas",
                    estado=True,
                    destacar="Paz y salvo",
                    filtro="estado",
                ),
                Grafica(
                    "Préstamos sin devolver",
                    TipoGrafica.BARRAS,
                    por="persona",
                    valores=("prestamos_pendientes", "vencidos"),
                ),
            ),
            nota="Queda pendiente quien tiene préstamos sin devolver o bienes a su cargo.",
        ),
        Reporte(
            clave="valor_categoria",
            titulo="Valor del inventario por categoría",
            descripcion="Cuántos bienes hay de cada categoría, en qué estado y cuánto valen.",
            columnas=(
                Columna("categoria", "Categoría"),
                Columna("cantidad", "Bienes", Tipo.NUMERO, sumar=True),
                Columna("buenos", "Buenos", Tipo.NUMERO, sumar=True),
                Columna("regulares", "Regulares", Tipo.NUMERO, sumar=True),
                Columna("danados", "Dañados", Tipo.NUMERO, sumar=True),
                Columna("valor", "Valor", Tipo.PESOS, sumar=True),
            ),
            filtros=(_SEDE, _UBICACION, _CATEGORIA, _RESPONSABLE, *_INGRESO),
            generar=selectors.valor_por_categoria,
            graficas=(
                Grafica(
                    "En buen estado",
                    TipoGrafica.MEDIDOR,
                    valores=("buenos", "regulares", "danados"),
                    unidad="Bienes",
                    estado=True,
                    destacar="Buenos",
                ),
                Grafica(
                    "Valor por categoría",
                    TipoGrafica.DONA,
                    por="categoria",
                    valores=("valor",),
                    filtro="categoria",
                ),
                Grafica(
                    "Estado por categoría",
                    TipoGrafica.BARRAS,
                    por="categoria",
                    valores=("buenos", "regulares", "danados"),
                    estado=True,
                    apilada=True,
                ),
            ),
        ),
        Reporte(
            clave="entradas_periodo",
            titulo="Entradas por período",
            descripcion="Compras, donaciones, comodatos y dotaciones recibidas entre dos fechas.",
            columnas=(
                Columna("fecha", "Fecha", Tipo.FECHA),
                Columna("tipo", "Tipo"),
                Columna("origen", "Origen"),
                Columna("documento", "Documento"),
                Columna("registrada_por", "Registró"),
                Columna("bienes", "Bienes", Tipo.NUMERO, sumar=True),
                Columna("valor", "Valor", Tipo.PESOS, sumar=True),
            ),
            filtros=(
                _BUSCAR,
                Filtro("desde", "Desde", TipoFiltro.FECHA),
                Filtro("hasta", "Hasta", TipoFiltro.FECHA),
                Filtro("tipo", "Tipo", opciones=_tipos_entrada),
                Filtro("registrada_por", "Registró", opciones=_personas, entero=True),
            ),
            generar=selectors.entradas_por_periodo,
            graficas=(
                Grafica(
                    "Valor recibido por mes",
                    TipoGrafica.COLUMNAS,
                    por="fecha",
                    valores=("valor",),
                    por_mes=True,
                ),
                Grafica(
                    "Por tipo de entrada",
                    TipoGrafica.DONA,
                    por="tipo",
                    valores=("valor",),
                    filtro="tipo",
                ),
            ),
        ),
        Reporte(
            clave="mantenimientos_periodo",
            titulo="Mantenimientos",
            descripcion="Preventivos y correctivos: qué se hizo, a qué equipos y cuánto costó.",
            columnas=(
                Columna("fecha", "Fecha", Tipo.FECHA),
                Columna("codigo", "Código"),
                Columna("bien", "Bien"),
                Columna("categoria", "Categoría"),
                Columna("tipo", "Tipo"),
                Columna("estado", "Estado", Tipo.ESTADO),
                Columna("tecnico", "Técnico"),
                Columna("descripcion", "Trabajo"),
                Columna("costo", "Costo", Tipo.PESOS, sumar=True),
            ),
            filtros=(
                _BUSCAR,
                Filtro("desde", "Desde", TipoFiltro.FECHA),
                Filtro("hasta", "Hasta", TipoFiltro.FECHA),
                Filtro("tipo", "Tipo", opciones=_tipos_mantenimiento),
                Filtro("estado", "Estado", opciones=_estados_mantenimiento),
            ),
            generar=selectors.mantenimientos_periodo,
            graficas=(
                Grafica(
                    "Costo por categoría", TipoGrafica.DONA, por="categoria", valores=("costo",)
                ),
                Grafica(
                    "Mantenimientos por estado",
                    TipoGrafica.BARRAS,
                    por="estado",
                    unidad="Mantenimientos",
                ),
            ),
            horizontal=True,
        ),
        Reporte(
            clave="bajas_periodo",
            titulo="Bajas por período",
            descripcion="Bienes retirados del inventario: por qué, cuándo y por cuánto valor.",
            columnas=(
                Columna("fecha", "Fecha", Tipo.FECHA),
                Columna("acta", "Acta"),
                Columna("codigo", "Código"),
                Columna("bien", "Bien"),
                Columna("categoria", "Categoría"),
                Columna("motivo", "Motivo"),
                Columna("estado", "Estado", Tipo.ESTADO),
                Columna("valor", "Valor", Tipo.PESOS, sumar=True),
            ),
            filtros=(
                _BUSCAR,
                Filtro("desde", "Desde", TipoFiltro.FECHA),
                Filtro("hasta", "Hasta", TipoFiltro.FECHA),
                Filtro("motivo", "Motivo", opciones=_motivos_baja),
            ),
            generar=selectors.bajas_por_periodo,
            graficas=(
                Grafica(
                    "Valor retirado por motivo", TipoGrafica.DONA, por="motivo", valores=("valor",)
                ),
                Grafica(
                    "Bienes retirados por categoría",
                    TipoGrafica.BARRAS,
                    por="categoria",
                    unidad="Bienes",
                ),
            ),
            horizontal=True,
        ),
        Reporte(
            clave="existencias_minimas",
            titulo="Consumibles en existencia mínima",
            descripcion="Papelería, aseo y laboratorio que hay que volver a pedir.",
            columnas=(
                Columna("consumible", "Consumible"),
                Columna("grupo", "Grupo"),
                Columna("unidad", "Unidad"),
                Columna("ubicacion", "Ubicación"),
                Columna("existencia", "Hay", Tipo.NUMERO),
                Columna("minimo", "Mínimo", Tipo.NUMERO),
                Columna("pedir", "Sugerido pedir", Tipo.NUMERO, sumar=True),
                Columna("estado", "Estado", Tipo.ESTADO),
            ),
            filtros=(
                _BUSCAR,
                Filtro("grupo", "Grupo", opciones=_grupos_consumibles),
                Filtro(
                    "ubicacion",
                    "Ubicación",
                    opciones=_ubicaciones_consumibles,
                    columna="ubicacion",
                ),
                Filtro(
                    "estado",
                    "Estado",
                    opciones=_iguales("Agotado", "Bajo el mínimo", "En el mínimo"),
                    columna="estado",
                ),
            ),
            generar=selectors.existencias_minimas,
            graficas=(
                Grafica(
                    "Hay frente al mínimo",
                    TipoGrafica.BARRAS,
                    por="consumible",
                    valores=("existencia", "minimo"),
                ),
                Grafica(
                    "Estado",
                    TipoGrafica.DONA,
                    por="estado",
                    unidad="Consumibles",
                    estado=True,
                    filtro="estado",
                ),
            ),
            nota="El sugerido para pedir deja la existencia en el doble del mínimo.",
        ),
        Reporte(
            clave="consumo_persona",
            titulo="Consumo por persona",
            descripcion="Qué consumibles se entregaron a cada persona y cuándo.",
            columnas=(
                Columna("persona", "Persona"),
                Columna("fecha", "Fecha", Tipo.FECHA_HORA),
                Columna("consumible", "Consumible"),
                Columna("unidad", "Unidad"),
                Columna("cantidad", "Cantidad", Tipo.NUMERO),
                Columna("detalle", "Detalle"),
            ),
            filtros=(
                _BUSCAR,
                Filtro("desde", "Desde", TipoFiltro.FECHA),
                Filtro("hasta", "Hasta", TipoFiltro.FECHA),
                Filtro("grupo", "Grupo", opciones=_grupos_consumibles),
            ),
            generar=selectors.consumo_por_persona,
            agrupar_por="persona",
            graficas=(
                Grafica(
                    "Entregas por persona", TipoGrafica.BARRAS, por="persona", unidad="Entregas"
                ),
                Grafica(
                    "Lo que más se gasta",
                    TipoGrafica.BARRAS,
                    por="consumible",
                    valores=("cantidad",),
                    maximo=6,
                ),
            ),
        ),
    )
}


@dataclass
class Resultado:
    reporte: Reporte
    filas: list[dict[str, Any]]
    filtros_aplicados: list[tuple[str, str]]
    generado: datetime

    @property
    def totales(self) -> dict[str, Decimal | int]:
        return sumar(self.reporte, self.filas)


def sumar(reporte: Reporte, filas: list[dict[str, Any]]) -> dict[str, Decimal | int]:
    return {c.clave: sum(f[c.clave] for f in filas) for c in reporte.columnas if c.sumar}


def _sin_tildes(texto: str) -> str:
    normal = unicodedata.normalize("NFKD", texto.lower())
    return "".join(c for c in normal if not unicodedata.combining(c))


def leer_filtros(
    reporte: Reporte, parametros: Mapping[str, str]
) -> tuple[dict[str, Any], list[tuple[str, str]]]:
    """Valida los filtros que llegan por la URL. Devuelve los valores y su texto legible."""
    valores: dict[str, Any] = {}
    aplicados: list[tuple[str, str]] = []
    for filtro in reporte.filtros:
        valor = (parametros.get(filtro.clave) or "").strip()
        if not valor:
            continue
        if filtro.tipo == TipoFiltro.CASILLA:
            if valor.lower() in {"true", "1", "si"}:
                valores[filtro.clave] = True
                aplicados.append((filtro.titulo, "Sí"))
        elif filtro.tipo == TipoFiltro.FECHA:
            try:
                fecha = date.fromisoformat(valor)
            except ValueError:
                raise ReglaDeNegocio("Fecha inválida. Use AAAA-MM-DD.", filtro.clave) from None
            valores[filtro.clave] = fecha
            aplicados.append((filtro.titulo, f"{fecha:%d/%m/%Y}"))
        elif filtro.tipo == TipoFiltro.TEXTO:
            valores[filtro.clave] = valor[:100]
            aplicados.append((filtro.titulo, f"“{valor[:100]}”"))
        elif filtro.tipo == TipoFiltro.NUMERO:
            try:
                numero = Decimal(valor.replace(".", "").replace(",", "."))
            except InvalidOperation:
                raise ReglaDeNegocio("Escriba solo números.", filtro.clave) from None
            valores[filtro.clave] = numero
            aplicados.append((filtro.titulo, f"{numero:,.0f}".replace(",", ".")))
        else:
            opciones = dict(filtro.opciones() if filtro.opciones else [])
            if valor not in opciones:
                raise ReglaDeNegocio("Opción no válida.", filtro.clave)
            valores[filtro.clave] = int(valor) if filtro.entero else valor
            aplicados.append((filtro.titulo, opciones[valor]))
    desde, hasta = valores.get("desde"), valores.get("hasta")
    if desde and hasta and desde > hasta:
        raise ReglaDeNegocio("La fecha inicial es posterior a la final.", "desde")
    return valores, aplicados


def _cumple(fila: dict[str, Any], filtro: Filtro, valor: Any) -> bool:
    actual = fila[filtro.columna]
    if filtro.comparar == ">=":
        return Decimal(actual) >= valor
    if filtro.comparar == "<=":
        return Decimal(actual) <= valor
    return str(actual) == str(valor)


def _buscar(reporte: Reporte, filas: list[dict[str, Any]], texto: str) -> list[dict[str, Any]]:
    """Cada palabra tiene que aparecer en alguna columna de texto (sin importar tildes)."""
    palabras = _sin_tildes(texto).split()
    columnas = [c.clave for c in reporte.columnas if c.tipo in {Tipo.TEXTO, Tipo.ESTADO}]

    def coincide(fila: dict[str, Any]) -> bool:
        contenido = _sin_tildes(" ".join(str(fila[c] or "") for c in columnas))
        return all(p in contenido for p in palabras)

    return [f for f in filas if coincide(f)]


def generar(reporte: Reporte, parametros: Mapping[str, str]) -> Resultado:
    valores, aplicados = leer_filtros(reporte, parametros)
    al_selector = {
        f.clave: valores[f.clave]
        for f in reporte.filtros
        if f.clave in valores and f.columna is None and f.tipo != TipoFiltro.TEXTO
    }
    filas = reporte.generar(**al_selector)
    # ponytail: estos filtros recorren las filas en Python; sobra para un colegio.
    for f in reporte.filtros:
        if f.clave not in valores:
            continue
        if f.tipo == TipoFiltro.TEXTO and f.columna is None:
            filas = _buscar(reporte, filas, valores[f.clave])
        elif f.columna is not None:
            filas = [fila for fila in filas if _cumple(fila, f, valores[f.clave])]
    return Resultado(
        reporte=reporte,
        filas=filas,
        filtros_aplicados=aplicados,
        generado=timezone.localtime(),
    )

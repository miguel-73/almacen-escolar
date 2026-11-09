"""Lecturas de cada reporte. Cada función devuelve filas planas, ya ordenadas por su grupo."""

from datetime import date
from decimal import Decimal
from typing import Any

from django.contrib.auth import get_user_model
from django.contrib.auth.models import AbstractBaseUser
from django.db.models import Count, F, Q, QuerySet, Sum
from django.utils import timezone

from apps.bajas.models import BajaItem
from apps.consumibles.models import Consumible, MovimientoConsumible
from apps.inventario.models import Bien, Entrada
from apps.inventario.selectors import bienes_listar
from apps.mantenimientos.models import Mantenimiento
from apps.prestamos.models import PrestamoItem
from apps.usuarios.roles import es_administrador, nombre_rol, rol_de

Fila = dict[str, Any]


def _nombre(usuario: AbstractBaseUser | None) -> str:
    if usuario is None:
        return ""
    return usuario.get_full_name() or usuario.get_username()


def _ubicacion(bien: Bien) -> str:
    return f"{bien.ubicacion.sede.nombre} · {bien.ubicacion.nombre}"


def _marca_modelo(bien: Bien) -> str:
    return " ".join(p for p in (bien.marca.nombre if bien.marca else "", bien.modelo) if p)


def _por_ingreso_y_responsable(
    bienes: QuerySet[Bien],
    *,
    responsable: int | None = None,
    desde: date | None = None,
    hasta: date | None = None,
) -> QuerySet[Bien]:
    if responsable:
        bienes = bienes.filter(responsable_id=responsable)
    if desde:
        bienes = bienes.filter(entrada__fecha__gte=desde)
    if hasta:
        bienes = bienes.filter(entrada__fecha__lte=hasta)
    return bienes


def inventario_por_ubicacion(
    *,
    sede: int | None = None,
    ubicacion: int | None = None,
    categoria: int | None = None,
    estado: str = "",
    responsable: int | None = None,
    marca: int | None = None,
    desde: date | None = None,
    hasta: date | None = None,
) -> list[Fila]:
    bienes = bienes_listar(
        sede_id=sede, ubicacion_id=ubicacion, categoria_id=categoria, estado=estado
    ).order_by("ubicacion__sede__nombre", "ubicacion__nombre", "codigo")
    bienes = _por_ingreso_y_responsable(bienes, responsable=responsable, desde=desde, hasta=hasta)
    if marca:
        bienes = bienes.filter(marca_id=marca)
    return [
        {
            "ubicacion": _ubicacion(b),
            "codigo": b.codigo,
            "bien": b.nombre,
            "categoria": b.categoria.nombre,
            "marca_modelo": _marca_modelo(b),
            "serial": b.serial,
            "estado": b.get_estado_display(),
            "responsable": _nombre(b.responsable),
            "valor": b.valor,
        }
        for b in bienes
    ]


def bienes_por_responsable(
    *,
    responsable: int | None = None,
    incluir_sin_responsable: bool = False,
    sede: int | None = None,
    categoria: int | None = None,
    estado: str = "",
) -> list[Fila]:
    bienes = bienes_listar(sede_id=sede, categoria_id=categoria, estado=estado).order_by(
        "responsable__first_name", "responsable__last_name", "codigo"
    )
    if responsable:
        bienes = bienes.filter(responsable_id=responsable)
    elif not incluir_sin_responsable:
        bienes = bienes.filter(responsable__isnull=False)
    filas = [
        {
            "responsable": _nombre(b.responsable) or "Sin responsable",
            "codigo": b.codigo,
            "bien": b.nombre,
            "categoria": b.categoria.nombre,
            "ubicacion": _ubicacion(b),
            "estado": b.get_estado_display(),
            "valor": b.valor,
        }
        for b in bienes
    ]
    # Los que no tienen responsable van al final.
    return sorted(filas, key=lambda f: f["responsable"] == "Sin responsable")


def prestamos_vencidos(
    *, solicitante: int | None = None, desde: date | None = None, hasta: date | None = None
) -> list[Fila]:
    ahora = timezone.now()
    items = (
        PrestamoItem.objects.filter(devuelto_en__isnull=True, prestamo__fecha_limite__lt=ahora)
        .select_related("prestamo__solicitante", "bien")
        .order_by(
            "prestamo__solicitante__first_name",
            "prestamo__solicitante__last_name",
            "prestamo__fecha_limite",
            "bien__codigo",
        )
    )
    if solicitante:
        items = items.filter(prestamo__solicitante_id=solicitante)
    if desde:
        items = items.filter(prestamo__fecha_limite__date__gte=desde)
    if hasta:
        items = items.filter(prestamo__fecha_limite__date__lte=hasta)
    return [
        {
            "solicitante": _nombre(i.prestamo.solicitante),
            "prestamo": f"#{i.prestamo_id}",
            "codigo": i.bien.codigo,
            "bien": i.bien.nombre,
            "piezas": i.piezas_entregadas,
            "fecha_prestamo": i.prestamo.fecha_prestamo,
            "fecha_limite": i.prestamo.fecha_limite,
            "dias_retraso": (ahora - i.prestamo.fecha_limite).days,
        }
        for i in items
    ]


def paz_y_salvo() -> list[Fila]:
    """Una fila por persona activa. Queda pendiente quien tiene préstamos o bienes a cargo."""
    ahora = timezone.now()
    abiertos = Q(prestamos__items__devuelto_en__isnull=True)
    personas = (
        get_user_model()
        .objects.filter(is_active=True)
        .prefetch_related("groups__permisos_rol")
        .annotate(
            pendientes=Count("prestamos__items", filter=abiertos, distinct=True),
            vencidos=Count(
                "prestamos__items",
                filter=abiertos & Q(prestamos__fecha_limite__lt=ahora),
                distinct=True,
            ),
            a_cargo=Count(
                "asignaciones__items",
                filter=Q(asignaciones__items__devuelto_en__isnull=True),
                distinct=True,
            ),
        )
        .order_by("first_name", "last_name", "username")
    )
    filas = []
    for p in personas:
        rol = rol_de(p)
        filas.append(
            {
                "persona": _nombre(p),
                "usuario": p.get_username(),
                "rol": "Administrador del sistema"
                if es_administrador(p)
                else nombre_rol(rol)
                if rol
                else "Sin rol",
                "bienes_a_cargo": p.a_cargo,
                "prestamos_pendientes": p.pendientes,
                "vencidos": p.vencidos,
                "estado": "Pendiente" if p.pendientes or p.a_cargo else "Paz y salvo",
            }
        )
    return filas


def valor_por_categoria(
    *,
    sede: int | None = None,
    ubicacion: int | None = None,
    categoria: int | None = None,
    responsable: int | None = None,
    desde: date | None = None,
    hasta: date | None = None,
) -> list[Fila]:
    bienes = _por_ingreso_y_responsable(
        bienes_listar(sede_id=sede, ubicacion_id=ubicacion, categoria_id=categoria),
        responsable=responsable,
        desde=desde,
        hasta=hasta,
    )
    por_categoria = (
        bienes.values("categoria__nombre")
        .annotate(
            cantidad=Count("id"),
            buenos=Count("id", filter=Q(estado=Bien.Estado.BUENO)),
            regulares=Count("id", filter=Q(estado=Bien.Estado.REGULAR)),
            danados=Count("id", filter=Q(estado=Bien.Estado.DANADO)),
            valor=Sum("valor"),
        )
        .order_by("categoria__nombre")
    )
    return [
        {
            "categoria": c["categoria__nombre"],
            "cantidad": c["cantidad"],
            "buenos": c["buenos"],
            "regulares": c["regulares"],
            "danados": c["danados"],
            "valor": c["valor"] or Decimal("0"),
        }
        for c in por_categoria
    ]


def entradas_por_periodo(
    *,
    desde: date | None = None,
    hasta: date | None = None,
    tipo: str = "",
    registrada_por: int | None = None,
) -> list[Fila]:
    entradas = (
        Entrada.objects.select_related("registrada_por")
        .annotate(total_bienes=Count("bienes"), valor=Sum("bienes__valor"))
        .order_by("fecha", "id")
    )
    if desde:
        entradas = entradas.filter(fecha__gte=desde)
    if hasta:
        entradas = entradas.filter(fecha__lte=hasta)
    if tipo:
        entradas = entradas.filter(tipo=tipo)
    if registrada_por:
        entradas = entradas.filter(registrada_por_id=registrada_por)
    return [
        {
            "fecha": e.fecha,
            "tipo": e.get_tipo_display(),
            "origen": e.origen,
            "documento": e.documento_referencia,
            "registrada_por": _nombre(e.registrada_por),
            "bienes": e.total_bienes,
            "valor": e.valor or Decimal("0"),
        }
        for e in entradas
    ]


def existencias_minimas(*, grupo: str = "") -> list[Fila]:
    """Consumibles en el mínimo o por debajo, primero los agotados."""
    consumibles = Consumible.objects.filter(
        activo=True, existencia__lte=F("minimo")
    ).select_related("ubicacion__sede")
    if grupo:
        consumibles = consumibles.filter(grupo=grupo)
    filas = [
        {
            "consumible": c.nombre,
            "grupo": c.get_grupo_display(),
            "unidad": c.unidad,
            "ubicacion": str(c.ubicacion),
            "existencia": c.existencia,
            "minimo": c.minimo,
            "pedir": max(c.minimo * 2 - c.existencia, 0),
            "estado": "Agotado"
            if c.existencia == 0
            else "Bajo el mínimo"
            if c.existencia < c.minimo
            else "En el mínimo",
        }
        for c in consumibles
    ]
    return sorted(filas, key=lambda f: (f["existencia"] > 0, f["consumible"]))


def consumo_por_persona(
    *, desde: date | None = None, hasta: date | None = None, grupo: str = ""
) -> list[Fila]:
    """Lo que el almacén entregó a cada persona (salidas de consumibles con quien recibió)."""
    salidas = (
        MovimientoConsumible.objects.filter(tipo=MovimientoConsumible.Tipo.SALIDA)
        .select_related("consumible", "receptor")
        .order_by("receptor__first_name", "receptor__last_name", "-fecha")
    )
    if desde:
        salidas = salidas.filter(fecha__date__gte=desde)
    if hasta:
        salidas = salidas.filter(fecha__date__lte=hasta)
    if grupo:
        salidas = salidas.filter(consumible__grupo=grupo)
    return [
        {
            "persona": _nombre(m.receptor) or "Sin registrar",
            "fecha": m.fecha,
            "consumible": m.consumible.nombre,
            "unidad": m.consumible.unidad,
            "cantidad": -m.cantidad,
            "detalle": m.detalle,
        }
        for m in salidas
    ]


def bajas_por_periodo(
    *, desde: date | None = None, hasta: date | None = None, motivo: str = ""
) -> list[Fila]:
    items = BajaItem.objects.select_related("baja", "bien__categoria").order_by(
        "-baja__fecha", "-baja_id", "bien__codigo"
    )
    if desde:
        items = items.filter(baja__fecha__gte=desde)
    if hasta:
        items = items.filter(baja__fecha__lte=hasta)
    if motivo:
        items = items.filter(baja__motivo=motivo)
    return [
        {
            "fecha": i.baja.fecha,
            "acta": i.baja.numero,
            "codigo": i.bien.codigo,
            "bien": i.bien.nombre,
            "categoria": i.bien.categoria.nombre,
            "motivo": i.baja.get_motivo_display(),
            "estado": i.get_estado_display(),
            "valor": i.valor,
        }
        for i in items
    ]


def mantenimientos_periodo(
    *, desde: date | None = None, hasta: date | None = None, tipo: str = "", estado: str = ""
) -> list[Fila]:
    mantenimientos = Mantenimiento.objects.select_related("bien__categoria").order_by(
        "-fecha_programada", "-id"
    )
    if desde:
        mantenimientos = mantenimientos.filter(fecha_programada__gte=desde)
    if hasta:
        mantenimientos = mantenimientos.filter(fecha_programada__lte=hasta)
    if tipo:
        mantenimientos = mantenimientos.filter(tipo=tipo)
    if estado:
        mantenimientos = mantenimientos.filter(estado=estado)
    return [
        {
            "fecha": m.fecha_programada,
            "codigo": m.bien.codigo,
            "bien": m.bien.nombre,
            "categoria": m.bien.categoria.nombre,
            "tipo": m.get_tipo_display(),
            "estado": m.get_estado_display(),
            "tecnico": m.tecnico,
            "descripcion": m.descripcion,
            "costo": m.costo,
        }
        for m in mantenimientos
    ]

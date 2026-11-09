from io import BytesIO

import pytest
from django.core.management import call_command
from openpyxl import load_workbook

from apps.reportes.catalogo import REPORTES
from apps.usuarios.roles import Rol
from tests.conftest import cliente_de

pytestmark = pytest.mark.django_db
URL = "/api/reportes/"


@pytest.fixture
def rectoria(crear_usuario, settings):
    settings.DEMO_CLAVE = "clave-de-prueba-123"
    call_command("cargar_demo")
    return cliente_de(crear_usuario("rectora", Rol.RECTORIA))


def test_catalogo_lista_todos_los_reportes(rectoria) -> None:
    catalogo = rectoria.get(URL).json()

    assert [r["clave"] for r in catalogo] == list(REPORTES)
    assert [r["clave"] for r in catalogo if r["ejemplo"]] == []


def test_docente_no_ve_reportes(crear_usuario) -> None:
    docente = cliente_de(crear_usuario("doc", Rol.DOCENTE))

    assert docente.get(URL).status_code == 403
    assert docente.get(f"{URL}paz_y_salvo/").status_code == 403


def test_inventario_por_ubicacion_suma_el_valor_y_agrupa(rectoria) -> None:
    datos = rectoria.get(f"{URL}inventario_ubicacion/").json()

    assert len(datos["filas"]) == 19
    assert datos["totales"] == {"valor": 31_820_000}
    assert datos["agrupar_por"] == "ubicacion"
    assert datos["filas"][0]["ubicacion"] == "Sede principal · Bodega de deportes"
    assert [f["clave"] for f in datos["filtros"]][:5] == [
        "q",
        "sede",
        "ubicacion",
        "categoria",
        "estado",
    ]


def test_filtro_por_estado_y_texto_de_filtros_aplicados(rectoria) -> None:
    datos = rectoria.get(f"{URL}inventario_ubicacion/", {"estado": "danado"}).json()

    assert [f["codigo"] for f in datos["filas"]] == ["TEC-00012"]
    assert datos["filtros_aplicados"] == [{"titulo": "Estado", "valor": "Dañado"}]


def test_filtro_invalido_y_reporte_inexistente(rectoria) -> None:
    assert rectoria.get(f"{URL}inventario_ubicacion/", {"sede": "999"}).json() == {
        "sede": ["Opción no válida."]
    }
    fechas = rectoria.get(f"{URL}entradas_periodo/", {"desde": "2026-05-02", "hasta": "2026-05-01"})
    assert fechas.status_code == 400
    assert rectoria.get(f"{URL}no_existe/").status_code == 404


def test_bienes_por_responsable(rectoria) -> None:
    filas = rectoria.get(f"{URL}bienes_responsable/").json()["filas"]
    con_sin_responsable = rectoria.get(
        f"{URL}bienes_responsable/", {"incluir_sin_responsable": "true"}
    ).json()["filas"]

    assert len(filas) == 17
    assert sum(f["responsable"] == "Jorge Torres" for f in filas) == 10
    assert len(con_sin_responsable) == 19
    assert con_sin_responsable[-1]["responsable"] == "Sin responsable"


def test_prestamos_vencidos_y_paz_y_salvo(rectoria) -> None:
    vencidos = rectoria.get(f"{URL}prestamos_vencidos/").json()["filas"]
    pendientes = rectoria.get(f"{URL}paz_y_salvo/", {"estado": "Pendiente"}).json()

    assert [f["codigo"] for f in vencidos] == ["TEC-00001", "TEC-00002", "TEC-00003"]
    assert {f["solicitante"] for f in vencidos} == {"Carlos Pérez"}
    assert vencidos[0]["dias_retraso"] == 1
    resumen = [
        (f["persona"], f["prestamos_pendientes"], f["vencidos"]) for f in pendientes["filas"]
    ]
    assert resumen == [
        ("Carlos Pérez", 3, 3),
        ("Laura Gómez", 1, 0),
    ]
    assert pendientes["totales"]["prestamos_pendientes"] == 4


def test_existencias_minimas_y_consumo_con_datos_reales(rectoria, usuario, crear_usuario) -> None:
    from apps.consumibles import services
    from apps.consumibles.models import MovimientoConsumible
    from apps.inventario.models import Ubicacion

    sala = Ubicacion.objects.first()

    toner = services.crear_consumible(
        datos={"nombre": "Tóner", "unidad": "Unidad", "ubicacion": sala, "minimo": 2},
        existencia_inicial=1,
        usuario=usuario,
    )
    services.crear_consumible(
        datos={"nombre": "Tiza", "unidad": "Caja", "ubicacion": sala, "minimo": 2},
        existencia_inicial=9,
        usuario=usuario,
    )
    ana = crear_usuario("ana", first_name="Ana", last_name="Ruiz")
    services.registrar_movimiento(
        consumible=toner,
        tipo=MovimientoConsumible.Tipo.SALIDA,
        cantidad=1,
        usuario=usuario,
        receptor=ana,
    )

    minimos = rectoria.get(f"{URL}existencias_minimas/").json()
    consumo = rectoria.get(f"{URL}consumo_persona/").json()

    assert minimos["ejemplo"] is False
    assert [(f["consumible"], f["estado"], f["pedir"]) for f in minimos["filas"]] == [
        ("Tóner", "Agotado", 4)
    ]
    assert [(f["persona"], f["consumible"], f["cantidad"]) for f in consumo["filas"]] == [
        ("Ana Ruiz", "Tóner", 1)
    ]


def test_excel_trae_encabezado_y_total(rectoria) -> None:
    respuesta = rectoria.get(f"{URL}valor_categoria/", {"formato": "xlsx"})

    assert respuesta["Content-Disposition"].startswith('attachment; filename="valor_categoria_')
    hoja = load_workbook(BytesIO(respuesta.content)).active
    filas = [[c for c in fila if c is not None] for fila in hoja.iter_rows(values_only=True)]
    assert filas[1] == ["Valor del inventario por categoría"]
    assert filas[-1] == ["Total (3 registros)", 19, 17, 1, 1, 31_820_000]


@pytest.mark.parametrize("clave", list(REPORTES))
@pytest.mark.parametrize("formato", ["xlsx", "pdf"])
def test_todos_los_reportes_se_descargan(rectoria, clave, formato) -> None:
    respuesta = rectoria.get(f"{URL}{clave}/", {"formato": formato})

    assert respuesta.status_code == 200
    assert respuesta.content[:4] == (b"%PDF" if formato == "pdf" else b"PK\x03\x04")


def test_graficas_salen_de_las_filas_del_reporte(rectoria) -> None:
    inventario = rectoria.get(f"{URL}inventario_ubicacion/").json()["graficas"]
    categorias = rectoria.get(f"{URL}valor_categoria/").json()["graficas"]

    medidor, por_categoria, arbol = inventario
    assert (medidor["tipo"], medidor["destacar"], medidor["filtro"]) == (
        "medidor",
        "Bueno",
        "estado",
    )
    assert medidor["puntos"] == [
        {"nombre": "Bueno", "valores": [17]},
        {"nombre": "Regular", "valores": [1]},
        {"nombre": "Dañado", "valores": [1]},
    ]
    assert por_categoria["puntos"][0] == {"nombre": "Tecnología", "valores": [12]}
    assert arbol["formato"] == "pesos"
    assert arbol["puntos"][0] == {
        "nombre": "Sede principal · Sala de sistemas 1",
        "valores": [23_500_000],
    }
    buen_estado, _, apilada = categorias
    assert [p["nombre"] for p in buen_estado["puntos"]] == ["Buenos", "Regulares", "Dañados"]
    assert apilada["apilada"] is True
    assert [s["nombre"] for s in apilada["series"]] == ["Buenos", "Regulares", "Dañados"]
    assert {"nombre": "Tecnología", "valores": [11, 0, 1]} in apilada["puntos"]


def test_grafica_por_mes_y_otros(rectoria) -> None:
    call_command("ampliar_demo")

    meses = rectoria.get(f"{URL}entradas_periodo/").json()["graficas"][0]
    ubicaciones = rectoria.get(f"{URL}inventario_ubicacion/").json()["graficas"][2]

    assert len(meses["puntos"]) >= 6
    assert meses["puntos"][0]["nombre"][:3] in {
        "ene",
        "feb",
        "mar",
        "abr",
        "may",
        "jun",
        "jul",
        "ago",
        "sep",
        "oct",
        "nov",
        "dic",
    }
    assert len(ubicaciones["puntos"]) == 10
    assert ubicaciones["puntos"][-1]["nombre"] == "Otros"


def test_buscador_sin_tildes_y_filtros_por_columna(rectoria) -> None:
    def codigos(clave: str, **filtros) -> list[str]:
        filas = rectoria.get(f"{URL}{clave}/", filtros).json()["filas"]
        return [f.get("codigo") or f.get("persona") or f.get("consumible") for f in filas]

    assert codigos("inventario_ubicacion", q="microscopio regular") == ["LAB-00003"]
    assert len(codigos("inventario_ubicacion", q="PORTATIL")) == 10
    assert len(codigos("inventario_ubicacion", valor_min="1.000.000")) == 12
    assert codigos("inventario_ubicacion", valor_min="700000", valor_max="800000") == [
        "LAB-00001",
        "LAB-00002",
        "LAB-00003",
        "LAB-00004",
    ]
    assert codigos("paz_y_salvo", rol="Docente", estado="Pendiente") == [
        "Carlos Pérez",
        "Laura Gómez",
    ]


def test_filtros_que_van_a_la_base(rectoria) -> None:
    demo = rectoria.get(f"{URL}inventario_ubicacion/").json()
    epson = next(
        o["valor"]
        for o in demo["filtros"]
        if o["clave"] == "marca"
        for o in o["opciones"]
        if o["nombre"] == "Epson"
    )
    jorge = next(
        o["valor"]
        for f in demo["filtros"]
        if f["clave"] == "responsable"
        for o in f["opciones"]
        if o["nombre"] == "Jorge Torres"
    )

    por_marca = rectoria.get(f"{URL}inventario_ubicacion/", {"marca": epson}).json()
    por_responsable = rectoria.get(f"{URL}valor_categoria/", {"responsable": jorge}).json()
    sin_entradas = rectoria.get(
        f"{URL}inventario_ubicacion/", {"desde": "2000-01-01", "hasta": "2000-12-31"}
    ).json()

    assert [f["codigo"] for f in por_marca["filas"]] == ["TEC-00011", "TEC-00012"]
    assert por_responsable["filas"] == [
        {
            "categoria": "Tecnología",
            "cantidad": 10,
            "buenos": 10,
            "regulares": 0,
            "danados": 0,
            "valor": 23_500_000.0,
        }
    ]
    assert sin_entradas["filas"] == []
    assert rectoria.get(f"{URL}inventario_ubicacion/", {"valor_min": "abc"}).json() == {
        "valor_min": ["Escriba solo números."]
    }

from datetime import timedelta

import pytest
from django.utils import timezone

from apps.prestamos.models import Prestamo

pytestmark = pytest.mark.django_db

URL = "/api/prestamos"


def _crear(api, docente, codigos, horas=2):
    return api.post(
        f"{URL}/",
        {
            "solicitante": docente.id,
            "fecha_limite": (timezone.now() + timedelta(hours=horas)).isoformat(),
            "codigos": codigos,
        },
        format="json",
    )


def test_prestar_devuelve_201_con_items(api, docente, bienes) -> None:
    respuesta = _crear(api, docente, ["DEP-00001"])

    assert respuesta.status_code == 201
    datos = respuesta.json()
    assert datos["solicitante_nombre"] == "Laura Gómez"
    assert datos["pendientes"] == 1
    assert datos["vencido"] is False
    assert datos["items"][0]["piezas_entregadas"] == 10


def test_prestar_algo_prestado_devuelve_400(api, docente, bienes) -> None:
    _crear(api, docente, ["TEC-00001"])

    respuesta = _crear(api, docente, ["TEC-00001"])

    assert respuesta.status_code == 400
    assert respuesta.json() == {"codigos": ["Ya están prestados: TEC-00001."]}


def test_devolucion_cierra_el_prestamo(api, docente, bienes) -> None:
    prestamo_id = _crear(api, docente, ["TEC-00001"]).json()["id"]

    respuesta = api.post(
        f"{URL}/{prestamo_id}/devolucion/",
        {"items": [{"codigo": "TEC-00001", "estado": "bueno", "piezas": 1}]},
        format="json",
    )

    assert respuesta.status_code == 200
    assert respuesta.json()["pendientes"] == 0
    assert respuesta.json()["items"][0]["recibido_por_nombre"] == "almacenista"


def test_listar_vencidos_y_resumen(api, docente, bienes) -> None:
    _crear(api, docente, ["TEC-00001"])
    vencido_id = _crear(api, docente, ["TEC-00002"]).json()["id"]
    Prestamo.objects.filter(pk=vencido_id).update(fecha_limite=timezone.now() - timedelta(hours=1))

    vencidos = api.get(f"{URL}/", {"estado": "vencidos"}).json()
    resumen = api.get(f"{URL}/resumen/").json()

    assert [p["id"] for p in vencidos["results"]] == [vencido_id]
    assert vencidos["results"][0]["vencido"] is True
    assert resumen == {"abiertos": 2, "vencidos": 1, "bienes_prestados": 2}


def test_historial_por_persona(api, docente, usuario, bienes) -> None:
    _crear(api, docente, ["TEC-00001"])

    del_docente = api.get(f"{URL}/", {"solicitante": docente.id}).json()
    de_otro = api.get(f"{URL}/", {"solicitante": usuario.id}).json()

    assert del_docente["count"] == 1
    assert de_otro["count"] == 0


def test_historial_del_bien_para_la_ficha(api, docente, bienes) -> None:
    _crear(api, docente, ["TEC-00003"])

    historial = api.get(f"{URL}/bien/TEC-00003/").json()

    assert historial[0]["solicitante_nombre"] == "Laura Gómez"
    assert historial[0]["devuelto_en"] is None


def test_buscar_solicitantes(api, docente) -> None:
    respuesta = api.get(f"{URL}/solicitantes/", {"q": "lau"}).json()

    assert respuesta == [{"id": docente.id, "nombre": "Laura Gómez", "foto": None}]


def test_filtro_de_estado_invalido_devuelve_400(api) -> None:
    assert api.get(f"{URL}/", {"estado": "perdidos"}).status_code == 400

import re

import pytest
from django.utils import timezone

from apps.inventario.models import Bien, Entrada
from apps.inventario.rotulos import (
    HOJA_CARTA_30,
    DatosRotulo,
    Formato,
    Papel,
    generar_pdf,
    generar_pdf_etiquetas,
)
from apps.inventario.services import ItemEntrada, registrar_entrada, url_ficha

URL = "/api/inventario/rotulos/"


def _paginas(pdf: bytes) -> int:
    return len(re.findall(rb"/Type /Page\b", pdf))


def _datos(n: int) -> list[DatosRotulo]:
    return [DatosRotulo(f"TEC-{i:05d}", "Portátil Lenovo", "Sede / Sala") for i in range(1, n + 1)]


@pytest.mark.parametrize("formato", list(Formato))
def test_generar_pdf_pasa_a_otra_hoja_cada_30(formato) -> None:
    pdf = generar_pdf(_datos(31), formato=formato, institucion="IE", url_ficha=str.lower)

    assert pdf.startswith(b"%PDF")
    assert _paginas(pdf) == 2


def test_generar_pdf_respeta_la_casilla_de_inicio() -> None:
    pdf = generar_pdf(_datos(2), formato=Formato.QR, institucion="IE", url_ficha=str, inicio=30)

    assert _paginas(pdf) == 2


@pytest.mark.parametrize("formato", list(Formato))
def test_etiquetas_una_por_pagina_del_tamano_exacto(formato) -> None:
    pdf = generar_pdf_etiquetas(
        _datos(3), papel=Papel.ETIQUETA_50X25, formato=formato, institucion="IE", url_ficha=str
    )

    assert _paginas(pdf) == 3
    # 50 x 25 mm en puntos: 141.73 x 70.87.
    assert re.search(rb"/MediaBox \[ 0 0 141\.7\d* 70\.8\d* \]", pdf)


def test_hoja_ubica_la_ultima_casilla_abajo_a_la_derecha() -> None:
    x, y = HOJA_CARTA_30.origen(29)

    assert round(x / 72, 4) == 5.6875
    assert round(y / 72, 4) == 0.5


def test_url_ficha_usa_el_front(settings) -> None:
    settings.FRONTEND_URL = "https://almacen.ejemplo.co"

    assert url_ficha("TEC-00001") == "HTTPS://ALMACEN.EJEMPLO.CO/B/TEC-00001"
    settings.FRONTEND_URL = "https://ejemplo.co/almacen/"
    assert url_ficha("TEC-00001") == "https://ejemplo.co/almacen/b/TEC-00001"


@pytest.fixture
def entrada(usuario, categoria, sala) -> Entrada:
    return registrar_entrada(
        usuario=usuario,
        tipo=Entrada.Tipo.DOTACION_SED,
        fecha=timezone.localdate(),
        origen="SED",
        items=[ItemEntrada(nombre="Portátil", categoria=categoria, ubicacion=sala, cantidad=3)],
    )


@pytest.mark.django_db
def test_rotulos_por_entrada_devuelve_pdf(api, entrada) -> None:
    respuesta = api.post(URL, {"entrada": entrada.id, "formato": "barras"}, format="json")

    assert respuesta.status_code == 200
    assert respuesta["Content-Type"] == "application/pdf"
    assert respuesta.content.startswith(b"%PDF")


@pytest.mark.django_db
def test_reimprimir_codigos_sueltos(api, entrada) -> None:
    respuesta = api.post(URL, {"codigos": ["TEC-00002"], "inicio": 7}, format="json")

    assert respuesta.status_code == 200


@pytest.mark.django_db
def test_codigo_dado_de_baja_o_inexistente_devuelve_400(api, entrada) -> None:
    Bien.objects.filter(codigo="TEC-00001").update(activo=False)

    respuesta = api.post(URL, {"codigos": ["TEC-00001", "TEC-00003", "XYZ-1"]}, format="json")

    assert respuesta.status_code == 400
    assert respuesta.json()["codigos"] == ["No existen o están dados de baja: TEC-00001, XYZ-1."]


@pytest.mark.django_db
@pytest.mark.parametrize(
    "cuerpo",
    [
        {},
        {"entrada": 1, "ubicacion": 1},
        {"entrada": 1, "inicio": 31},
        {"entrada": 1, "formato": "x"},
    ],
)
def test_solicitud_invalida_devuelve_400(api, cuerpo) -> None:
    assert api.post(URL, cuerpo, format="json").status_code == 400


@pytest.mark.django_db
def test_ubicacion_sin_bienes_devuelve_400(api, bodega) -> None:
    respuesta = api.post(URL, {"ubicacion": bodega.id}, format="json")

    assert respuesta.status_code == 400
    assert "No hay bienes" in respuesta.json()["detail"]


@pytest.mark.django_db
def test_api_etiquetas_para_impresora_de_rollo(api, entrada) -> None:
    respuesta = api.post(URL, {"entrada": entrada.id, "papel": "e60x40"}, format="json")

    assert respuesta.status_code == 200
    assert _paginas(respuesta.content) == 3


@pytest.mark.django_db
def test_la_ficha_trae_el_qr_del_rotulo(api, entrada, settings) -> None:
    settings.FRONTEND_URL = "https://almacen.ejemplo.co"
    datos = api.get("/api/inventario/bienes/TEC-00001/rotulo/").json()

    assert datos["url"] == "HTTPS://ALMACEN.EJEMPLO.CO/B/TEC-00001"
    assert len(datos["qr"]) == len(datos["qr"][0]) >= 21
    # Esquina de posición del QR: siete módulos oscuros arriba a la izquierda.
    assert datos["qr"][0][:7] == "1111111"

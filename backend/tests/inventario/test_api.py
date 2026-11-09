import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from django.utils import timezone
from rest_framework.test import APIClient

from apps.inventario.models import Bien, Entrada

pytestmark = pytest.mark.django_db

URL = "/api/inventario"


def _crear_dotacion(api, categoria, ubicacion, cantidad=3):
    return api.post(
        f"{URL}/entradas/",
        {
            "tipo": Entrada.Tipo.DOTACION_SED,
            "fecha": timezone.localdate().isoformat(),
            "origen": "Secretaría de Educación",
            "items": [
                {
                    "nombre": "Portátil",
                    "categoria": categoria.id,
                    "ubicacion": ubicacion.id,
                    "cantidad": cantidad,
                    "seriales": ["PF-1"],
                }
            ],
        },
        format="json",
    )


def test_sin_sesion_responde_401(db) -> None:
    assert APIClient().get(f"{URL}/bienes/").status_code == 401


def test_crear_entrada_devuelve_201_con_total(api, categoria, sala) -> None:
    respuesta = _crear_dotacion(api, categoria, sala)

    assert respuesta.status_code == 201
    assert respuesta.json()["total_bienes"] == 3
    assert respuesta.json()["registrada_por_nombre"] == "almacenista"


def test_crear_entrada_con_regla_rota_devuelve_400_en_el_campo(api, categoria, sala) -> None:
    respuesta = _crear_dotacion(api, categoria, sala, cantidad=0)

    assert respuesta.status_code == 400
    assert "items[0]" in respuesta.json()
    assert not Bien.objects.exists()


def test_crear_entrada_sin_items_devuelve_400(api) -> None:
    respuesta = api.post(
        f"{URL}/entradas/",
        {"tipo": "compra", "fecha": "2026-01-10", "origen": "X", "items": []},
        format="json",
    )

    assert respuesta.status_code == 400
    assert "items" in respuesta.json()


def test_ficha_por_codigo_y_su_kardex(api, categoria, sala) -> None:
    _crear_dotacion(api, categoria, sala)

    ficha = api.get(f"{URL}/bienes/TEC-00001/")
    kardex = api.get(f"{URL}/bienes/TEC-00001/movimientos/")

    assert ficha.status_code == 200
    assert ficha.json()["serial"] == "PF-1"
    assert ficha.json()["ubicacion_nombre"] == "Sede principal / Sala de sistemas 1"
    assert ficha.json()["entrada_tipo"] == "Dotación Secretaría de Educación"
    assert [m["tipo"] for m in kardex.json()] == ["ingreso"]


def test_codigo_inexistente_devuelve_404(api) -> None:
    assert api.get(f"{URL}/bienes/TEC-99999/").status_code == 404


def test_listar_bienes_filtra_por_texto_y_ubicacion(api, categoria, sala, bodega) -> None:
    _crear_dotacion(api, categoria, sala, cantidad=2)
    _crear_dotacion(api, categoria, bodega, cantidad=1)

    por_ubicacion = api.get(f"{URL}/bienes/", {"ubicacion": bodega.id}).json()
    por_texto = api.get(f"{URL}/bienes/", {"q": "pf-1"}).json()

    assert por_ubicacion["count"] == 1
    assert por_texto["count"] == 2


def test_filtro_con_estado_invalido_devuelve_400(api) -> None:
    assert api.get(f"{URL}/bienes/", {"estado": "roto"}).status_code == 400


def test_resumen_cuenta_bienes_por_estado_y_sede(api, categoria, sala) -> None:
    _crear_dotacion(api, categoria, sala, cantidad=4)

    resumen = api.get(f"{URL}/resumen/").json()

    assert resumen["total_bienes"] == 4
    assert resumen["por_estado"] == [{"estado": "bueno", "total": 4}]
    assert resumen["por_sede"] == [{"ubicacion__sede__nombre": "Sede principal", "total": 4}]
    assert resumen["ultimas_entradas"][0]["total_bienes"] == 4


def test_adjuntar_soporte_pdf(api, categoria, sala, settings, tmp_path) -> None:
    settings.MEDIA_ROOT = tmp_path
    entrada_id = _crear_dotacion(api, categoria, sala).json()["id"]
    archivo = SimpleUploadedFile("acta.pdf", b"%PDF-1.4", content_type="application/pdf")

    respuesta = api.post(f"{URL}/entradas/{entrada_id}/soporte/", {"archivo": archivo})

    assert respuesta.status_code == 200
    assert "/api/archivos/" in respuesta.json()["soporte"]


def test_soporte_con_extension_no_permitida_devuelve_400(api, categoria, sala) -> None:
    entrada_id = _crear_dotacion(api, categoria, sala).json()["id"]
    archivo = SimpleUploadedFile("virus.exe", b"MZ")

    respuesta = api.post(f"{URL}/entradas/{entrada_id}/soporte/", {"archivo": archivo})

    assert respuesta.status_code == 400


def test_categoria_normaliza_prefijo_y_no_lo_cambia_con_bienes(api, categoria, sala) -> None:
    nueva = api.post(f"{URL}/categorias/", {"nombre": "Laboratorio", "prefijo": " lab "})
    _crear_dotacion(api, categoria, sala, cantidad=1)

    cambio = api.patch(f"{URL}/categorias/{categoria.id}/", {"prefijo": "TECN"})

    assert nueva.json()["prefijo"] == "LAB"
    assert cambio.status_code == 400


def test_entradas_salen_de_la_mas_reciente_a_la_mas_vieja(api, categoria, sala, usuario) -> None:
    from datetime import date

    from apps.inventario.services import ItemEntrada, registrar_entrada

    for fecha in (date(2026, 5, 20), date(2026, 10, 16), date(2026, 6, 19)):
        registrar_entrada(
            usuario=usuario,
            tipo=Entrada.Tipo.COMPRA,
            fecha=fecha,
            origen=f"Proveedor {fecha:%m}",
            items=[ItemEntrada(nombre="Silla", categoria=categoria, ubicacion=sala)],
        )

    fechas = [e["fecha"] for e in api.get(f"{URL}/entradas/").json()["results"]]

    assert fechas == ["2026-10-16", "2026-06-19", "2026-05-20"]

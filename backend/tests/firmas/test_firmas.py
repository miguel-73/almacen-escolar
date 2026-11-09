import base64
from datetime import date
from io import BytesIO

import pytest
from django.utils import timezone
from PIL import Image, ImageDraw

from apps.asignaciones import services as asignaciones
from apps.bajas.acta import generar_acta
from apps.bajas.models import Baja
from apps.bajas.services import dar_de_baja
from apps.firmas.models import Firma
from apps.inventario.models import Entrada
from apps.inventario.services import ItemEntrada, registrar_entrada
from apps.usuarios.roles import Rol
from tests.conftest import cliente_de

pytestmark = pytest.mark.django_db
CLAVE = "x-Prueba-123"


@pytest.fixture(autouse=True)
def media_temporal(settings, tmp_path):
    settings.MEDIA_ROOT = tmp_path


def _trazo(vacio: bool = False) -> str:
    imagen = Image.new("RGBA", (400, 140), (0, 0, 0, 0))
    if not vacio:
        ImageDraw.Draw(imagen).line(
            [(20, 100), (120, 30), (220, 110), (380, 40)], fill="black", width=6
        )
    salida = BytesIO()
    imagen.save(salida, format="PNG")
    return "data:image/png;base64," + base64.b64encode(salida.getvalue()).decode()


@pytest.fixture
def baja(usuario, categoria, sala) -> Baja:
    entrada = registrar_entrada(
        usuario=usuario,
        tipo=Entrada.Tipo.COMPRA,
        fecha=date(2026, 1, 10),
        origen="Proveedor",
        items=[ItemEntrada(nombre="Video beam", categoria=categoria, ubicacion=sala, cantidad=2)],
    )
    return dar_de_baja(
        fecha=timezone.localdate(),
        motivo=Baja.Motivo.DANO,
        descripcion="Tarjeta quemada",
        autorizada_por="Comité",
        codigos=list(entrada.bienes.values_list("codigo", flat=True)),
        usuario=usuario,
    )


def test_firmar_con_clave_deja_huella_y_codigo(api, baja) -> None:
    url = f"/api/firmas/baja/{baja.pk}/"
    estado = api.get(url).json()
    assert [p["papel"] for p in estado["papeles"]] == ["almacenista", "rectoria", "control_interno"]
    assert [p["puedo_firmar"] for p in estado["papeles"]] == [True, False, False]

    mala = api.post(
        url, {"papel": "almacenista", "clave": "otra", "imagen": _trazo()}, format="json"
    )
    assert mala.status_code == 400
    assert "clave" in mala.json()

    vacia = api.post(
        url, {"papel": "almacenista", "clave": CLAVE, "imagen": _trazo(True)}, format="json"
    )
    assert vacia.status_code == 400

    hecha = api.post(
        url,
        {"papel": "almacenista", "clave": CLAVE, "imagen": _trazo(), "guardar": True},
        format="json",
    )
    assert hecha.status_code == 201, hecha.json()
    firma = Firma.objects.get()
    assert len(firma.huella) == 64
    assert hecha.json()["papeles"][0]["firma"]["codigo"] == firma.codigo
    assert hecha.json()["mi_firma"]

    otra_vez = api.post(
        url, {"papel": "almacenista", "clave": CLAVE, "usar_guardada": True}, format="json"
    )
    assert otra_vez.status_code == 400


def test_solo_firma_quien_le_corresponde(api, baja, crear_usuario) -> None:
    rectora = crear_usuario("rectora", Rol.RECTORIA, password=CLAVE)
    url = f"/api/firmas/baja/{baja.pk}/"

    assert (
        api.post(
            url, {"papel": "rectoria", "clave": CLAVE, "imagen": _trazo()}, format="json"
        ).status_code
        == 400
    )
    respuesta = cliente_de(rectora).post(
        url, {"papel": "rectoria", "clave": CLAVE, "imagen": _trazo()}, format="json"
    )
    assert respuesta.status_code == 201


def test_verificar_es_publico_y_detecta_cambios(api, baja, client) -> None:
    api.post(
        f"/api/firmas/baja/{baja.pk}/",
        {"papel": "almacenista", "clave": CLAVE, "imagen": _trazo()},
        format="json",
    )
    codigo = Firma.objects.get().codigo

    datos = client.get(f"/api/firmas/verificar/{codigo.lower()}/").json()
    assert datos["integro"] is True
    assert datos["numero"] == baja.numero

    Baja.objects.filter(pk=baja.pk).update(descripcion="Otra cosa")
    assert client.get(f"/api/firmas/verificar/{codigo}/").json()["integro"] is False
    assert client.get("/api/firmas/verificar/NO-EXISTE/").status_code == 404


def test_el_acta_lleva_la_firma(api, baja) -> None:
    api.post(
        f"/api/firmas/baja/{baja.pk}/",
        {"papel": "almacenista", "clave": CLAVE, "imagen": _trazo()},
        format="json",
    )

    pdf = generar_acta(baja)

    assert pdf.startswith(b"%PDF")
    assert b"/Subtype /Image" in pdf


def test_en_la_asignacion_firma_quien_recibe(usuario, categoria, sala, crear_usuario) -> None:
    entrada = registrar_entrada(
        usuario=usuario,
        tipo=Entrada.Tipo.DOTACION_SED,
        fecha=date(2026, 2, 1),
        origen="SED",
        items=[ItemEntrada(nombre="Portátil", categoria=categoria, ubicacion=sala, cantidad=1)],
    )
    docente = crear_usuario("docente1", Rol.DOCENTE, password=CLAVE)
    otro = crear_usuario("docente2", Rol.DOCENTE, password=CLAVE)
    asignacion = asignaciones.asignar(
        persona=docente,
        codigos=list(entrada.bienes.values_list("codigo", flat=True)),
        usuario=usuario,
    )
    url = f"/api/firmas/asignacion/{asignacion.pk}/"

    assert cliente_de(otro).get(url).status_code == 404
    estado = cliente_de(docente).get(url).json()
    assert [p["puedo_firmar"] for p in estado["papeles"]] == [False, True]
    respuesta = cliente_de(docente).post(
        url, {"papel": "recibe", "clave": CLAVE, "imagen": _trazo()}, format="json"
    )
    assert respuesta.status_code == 201


def _foto_de_firma() -> bytes:
    """Como una foto de la firma en papel: fondo gris claro, sombra y tinta azul."""
    imagen = Image.new("RGB", (1200, 700), (214, 212, 205))
    dibujo = ImageDraw.Draw(imagen)
    dibujo.rectangle([0, 500, 1200, 700], fill=(190, 188, 180))
    dibujo.line([(200, 400), (450, 220), (700, 420), (1000, 260)], fill=(25, 40, 120), width=9)
    salida = BytesIO()
    imagen.save(salida, format="JPEG")
    return salida.getvalue()


def test_subir_foto_de_firma_la_limpia_y_recorta(api, baja) -> None:
    from django.core.files.uploadedfile import SimpleUploadedFile

    archivo = SimpleUploadedFile("firma.jpg", _foto_de_firma(), content_type="image/jpeg")
    mala = api.post(
        "/api/firmas/mi-firma/", {"clave": "otra", "archivo": archivo}, format="multipart"
    )
    assert mala.status_code == 400

    archivo.seek(0)
    respuesta = api.post(
        "/api/firmas/mi-firma/", {"clave": CLAVE, "archivo": archivo}, format="multipart"
    )
    assert respuesta.status_code == 200, respuesta.json()
    assert api.get("/api/firmas/mi-firma/").json()["firma"]

    from apps.usuarios.models import Perfil

    with Perfil.objects.get().firma.open("rb") as guardada:
        png = Image.open(guardada)
        png.load()
    # Recortada al trazo, con el papel transparente y la sombra descartada.
    assert png.size[0] <= 900 and png.size[1] < 300
    assert png.getpixel((0, 0))[3] == 0

    firmada = api.post(
        f"/api/firmas/baja/{baja.pk}/",
        {"papel": "almacenista", "clave": CLAVE, "usar_guardada": True},
        format="json",
    )
    assert firmada.status_code == 201


def test_dibujar_firma_en_el_perfil_y_hoja_en_blanco(api) -> None:
    hecha = api.post("/api/firmas/mi-firma/", {"clave": CLAVE, "imagen": _trazo()}, format="json")
    vacia = api.post(
        "/api/firmas/mi-firma/", {"clave": CLAVE, "imagen": _trazo(True)}, format="json"
    )

    assert hecha.status_code == 200
    assert vacia.status_code == 400

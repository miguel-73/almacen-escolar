import pytest
from django.core.management import call_command

from apps.usuarios.roles import Rol
from tests.conftest import cliente_de

pytestmark = pytest.mark.django_db
URL = "/api/reportes/tablero/"


@pytest.fixture
def demo(settings) -> None:
    settings.DEMO_CLAVE = "clave-de-prueba-123"
    call_command("cargar_demo")


def test_tablero_trae_cifras_alertas_graficas_y_actividad(demo, crear_usuario) -> None:
    datos = cliente_de(crear_usuario("rec", Rol.RECTORIA)).get(URL).json()

    assert datos["cifras"] == {
        "bienes": 19,
        "valor": 31_820_000.0,
        "prestados": 4,
        "prestamos_abiertos": 2,
        "vencidos": 1,
        "buen_estado": 89,
    }
    vencido = datos["alertas"][0]
    assert (vencido["tono"], vencido["titulo"]) == ("peligro", "Carlos Pérez debe 3 bienes")
    titulos = [a["titulo"] for a in datos["alertas"]]
    assert {"1 bien dañado", "2 bienes sin responsable"} <= set(titulos)
    medidor, valor_mes, prestamos_mes, categorias = datos["graficas"]
    assert medidor["destacar"] == "Bueno"
    assert len(valor_mes["puntos"]) == len(prestamos_mes["puntos"]) == 6
    assert sum(p["valores"][0] for p in valor_mes["puntos"]) == 31_820_000
    assert categorias["puntos"][0] == {"nombre": "Tecnología", "valores": [12]}
    assert len(datos["actividad"]) == 7


def test_docente_solo_ve_alertas_de_sus_prestamos(demo) -> None:
    from django.contrib.auth import get_user_model

    laura = get_user_model().objects.get(username="lgomez")

    datos = cliente_de(laura).get(URL).json()

    assert datos["cifras"]["prestamos_abiertos"] == 1
    assert not any("Carlos" in a["titulo"] for a in datos["alertas"])

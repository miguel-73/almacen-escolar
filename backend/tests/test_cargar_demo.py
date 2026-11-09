import pytest
from django.core.management import CommandError, call_command

from apps.inventario.models import Bien
from apps.prestamos.selectors import resumen_prestamos

pytestmark = pytest.mark.django_db


def test_cargar_demo_arma_inventario_y_prestamos(settings) -> None:
    settings.DEMO_CLAVE = "clave-de-prueba-123"

    call_command("cargar_demo")

    assert Bien.objects.count() == 19
    assert Bien.objects.get(codigo="DEP-00002").piezas == 9
    assert resumen_prestamos() == {"abiertos": 2, "vencidos": 1, "bienes_prestados": 4}
    assert Bien.objects.filter(responsable__username="jtorres").count() == 10
    assert Bien.objects.filter(responsable__isnull=True).count() == 2


def test_cargar_demo_no_corre_dos_veces(settings) -> None:
    settings.DEMO_CLAVE = "clave-de-prueba-123"
    call_command("cargar_demo")

    with pytest.raises(CommandError, match="ya tiene bienes"):
        call_command("cargar_demo")


def test_cargar_demo_sin_clave_deja_al_demo_sin_acceso(settings) -> None:
    from django.contrib.auth import get_user_model

    settings.DEMO_CLAVE = ""

    call_command("cargar_demo")

    assert not get_user_model().objects.get(username="almacen.demo").has_usable_password()


def test_ampliar_demo_suma_meses_responsables_y_prestamos(settings) -> None:
    settings.DEMO_CLAVE = "clave-de-prueba-123"
    call_command("cargar_demo")

    call_command("ampliar_demo")

    assert Bien.objects.count() == 88
    assert Bien.objects.filter(responsable__isnull=True).count() == 5
    assert Bien.objects.filter(estado=Bien.Estado.DANADO).count() == 4
    assert resumen_prestamos() == {"abiertos": 5, "vencidos": 3, "bienes_prestados": 15}
    with pytest.raises(CommandError, match="ya está cargada"):
        call_command("ampliar_demo")


def test_ampliar_demo_exige_la_demo_base() -> None:
    with pytest.raises(CommandError, match="cargar_demo"):
        call_command("ampliar_demo")


def test_cargar_consumibles_demo(settings) -> None:
    from apps.consumibles.models import Consumible, Solicitud
    from apps.consumibles.selectors import resumen_consumibles

    settings.DEMO_CLAVE = "clave-de-prueba-123"
    call_command("cargar_demo")
    call_command("ampliar_demo")

    call_command("cargar_consumibles_demo")

    resumen = resumen_consumibles()
    assert resumen["total"] == 14
    assert resumen["por_pedir"] >= 3
    assert resumen["solicitudes_pendientes"] == 2
    assert set(Solicitud.objects.values_list("estado", flat=True)) == {
        "pendiente",
        "despachada",
        "rechazada",
    }
    assert all(c.existencia >= 0 for c in Consumible.objects.all())
    with pytest.raises(CommandError, match="Ya hay consumibles"):
        call_command("cargar_consumibles_demo")


def test_cargar_bajas_demo(settings) -> None:
    from apps.bajas.models import Baja

    settings.DEMO_CLAVE = "clave-de-prueba-123"
    call_command("cargar_demo")
    call_command("ampliar_demo")

    call_command("cargar_bajas_demo")

    assert Baja.objects.count() == 2
    assert Bien.objects.filter(activo=False).count() == 4
    with pytest.raises(CommandError, match="Ya hay bajas"):
        call_command("cargar_bajas_demo")


def test_cargar_asignaciones_demo(settings) -> None:
    from apps.asignaciones.models import Asignacion, AsignacionItem

    settings.DEMO_CLAVE = "clave-de-prueba-123"
    call_command("cargar_demo")
    call_command("ampliar_demo")

    call_command("cargar_asignaciones_demo")

    assert Asignacion.objects.count() >= 6
    assert AsignacionItem.objects.filter(devuelto_en__isnull=False).count() == 1
    with pytest.raises(CommandError, match="Ya hay asignaciones"):
        call_command("cargar_asignaciones_demo")


def test_cargar_mantenimientos_demo(settings) -> None:
    from apps.mantenimientos.models import Mantenimiento
    from apps.mantenimientos.selectors import resumen_mantenimientos

    settings.DEMO_CLAVE = "clave-de-prueba-123"
    call_command("cargar_demo")
    call_command("ampliar_demo")

    call_command("cargar_mantenimientos_demo")

    resumen = resumen_mantenimientos()
    assert resumen["en_curso"] == 1
    assert resumen["atrasados"] == 2
    assert Mantenimiento.objects.filter(estado="cancelado").count() == 1
    with pytest.raises(CommandError, match="Ya hay mantenimientos"):
        call_command("cargar_mantenimientos_demo")


def test_preparar_produccion_crea_el_admin_una_sola_vez(monkeypatch) -> None:
    from django.contrib.auth import get_user_model

    monkeypatch.setenv("ADMIN_USUARIO", "rectoria")
    monkeypatch.setenv("ADMIN_CLAVE", "Una-clave-larga-2026")
    monkeypatch.setenv("CARGAR_DEMO", "0")

    call_command("preparar_produccion")
    call_command("preparar_produccion")

    admin = get_user_model().objects.get(username="rectoria")
    assert admin.is_superuser and admin.check_password("Una-clave-larga-2026")


def test_preparar_produccion_restablece_la_clave_si_se_pide(monkeypatch) -> None:
    from django.contrib.auth import get_user_model

    monkeypatch.setenv("ADMIN_USUARIO", "rectoria")
    monkeypatch.setenv("ADMIN_CLAVE", "Clave-inicial-2026")
    call_command("preparar_produccion")
    monkeypatch.setenv("ADMIN_CLAVE", "Clave-nueva-2026-x")
    monkeypatch.setenv("ADMIN_RESETEAR", "1")

    call_command("preparar_produccion")

    assert get_user_model().objects.get(username="rectoria").check_password("Clave-nueva-2026-x")

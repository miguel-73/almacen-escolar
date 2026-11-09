from datetime import timedelta
from decimal import Decimal

import pytest
from django.utils import timezone

from apps.core.exceptions import ReglaDeNegocio
from apps.inventario.models import Bien, Entrada, Movimiento
from apps.inventario.services import ItemEntrada, asignar_codigos, registrar_entrada

pytestmark = pytest.mark.django_db


def _entrada(usuario, items, **extra):
    datos = {
        "usuario": usuario,
        "tipo": Entrada.Tipo.DOTACION_SED,
        "fecha": timezone.localdate(),
        "origen": "Secretaría de Educación",
        "items": items,
    }
    return registrar_entrada(**(datos | extra))


def test_asignar_codigos_sigue_el_consecutivo_por_prefijo() -> None:
    assert asignar_codigos("TEC", 2) == ["TEC-00001", "TEC-00002"]
    assert asignar_codigos("DEP", 1) == ["DEP-00001"]
    assert asignar_codigos("TEC", 1) == ["TEC-00003"]


def test_registrar_entrada_crea_un_bien_por_unidad_con_su_ingreso(
    usuario, categoria, marca, sala
) -> None:
    item = ItemEntrada(
        nombre="Portátil",
        categoria=categoria,
        ubicacion=sala,
        cantidad=10,
        marca=marca,
        valor_unitario=Decimal("1800000"),
        seriales=["S1", "S2"],
    )

    entrada = _entrada(usuario, [item])

    bienes = list(entrada.bienes.order_by("codigo"))
    assert len(bienes) == 10
    assert bienes[0].codigo == "TEC-00001"
    assert bienes[-1].codigo == "TEC-00010"
    assert [b.serial for b in bienes[:3]] == ["S1", "S2", ""]
    assert all(b.ubicacion == sala and b.estado == Bien.Estado.BUENO for b in bienes)
    ingresos = Movimiento.objects.filter(bien__entrada=entrada, tipo=Movimiento.Tipo.INGRESO)
    assert ingresos.count() == 10
    assert ingresos.first().ubicacion_destino == sala


def test_registrar_entrada_con_varias_categorias_usa_cada_prefijo(
    usuario, categoria, categoria_deportes, bodega
) -> None:
    entrada = _entrada(
        usuario,
        [
            ItemEntrada(nombre="Tableta", categoria=categoria, ubicacion=bodega, cantidad=2),
            ItemEntrada(nombre="Balón", categoria=categoria_deportes, ubicacion=bodega, cantidad=3),
        ],
    )

    codigos = sorted(entrada.bienes.values_list("codigo", flat=True))
    assert codigos == ["DEP-00001", "DEP-00002", "DEP-00003", "TEC-00001", "TEC-00002"]


@pytest.mark.parametrize(
    ("cambio", "campo"),
    [
        ({"cantidad": 0}, "items[0]"),
        ({"cantidad": 501}, "items[0]"),
        ({"cantidad": 1, "seriales": ["A", "B"]}, "items[0]"),
    ],
)
def test_registrar_entrada_rechaza_items_invalidos(
    usuario, categoria, bodega, cambio, campo
) -> None:
    item = ItemEntrada(nombre="Portátil", categoria=categoria, ubicacion=bodega, **cambio)

    with pytest.raises(ReglaDeNegocio) as error:
        _entrada(usuario, [item])

    assert error.value.campo == campo
    assert not Bien.objects.exists()


def test_registrar_entrada_rechaza_fecha_futura(usuario, categoria, bodega) -> None:
    item = ItemEntrada(nombre="Portátil", categoria=categoria, ubicacion=bodega)

    with pytest.raises(ReglaDeNegocio) as error:
        _entrada(usuario, [item], fecha=timezone.localdate() + timedelta(days=1))

    assert error.value.campo == "fecha"


def test_registrar_entrada_rechaza_ubicacion_inactiva(usuario, categoria, bodega) -> None:
    bodega.activo = False
    bodega.save()
    item = ItemEntrada(nombre="Portátil", categoria=categoria, ubicacion=bodega)

    with pytest.raises(ReglaDeNegocio):
        _entrada(usuario, [item])

    assert not Entrada.objects.exists()


def test_registrar_entrada_sin_items_se_rechaza(usuario) -> None:
    with pytest.raises(ReglaDeNegocio) as error:
        _entrada(usuario, [])

    assert error.value.campo == "items"

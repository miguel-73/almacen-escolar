from datetime import timedelta

import pytest
from django.utils import timezone

from apps.core.exceptions import ReglaDeNegocio
from apps.inventario.models import Bien, Movimiento
from apps.prestamos.models import PrestamoItem
from apps.prestamos.services import Devolucion, devolver, prestar

pytestmark = pytest.mark.django_db


def _prestar(usuario, docente, codigos, horas=2):
    return prestar(
        solicitante=docente,
        entregado_por=usuario,
        fecha_limite=timezone.now() + timedelta(hours=horas),
        codigos=codigos,
    )


def test_prestar_kit_y_portatil_deja_items_y_kardex(usuario, docente, bienes) -> None:
    prestamo = _prestar(usuario, docente, ["DEP-00001", "TEC-00001"])

    items = {i.bien.codigo: i for i in prestamo.items.all()}
    assert items["DEP-00001"].piezas_entregadas == 10
    assert items["TEC-00001"].piezas_entregadas == 1
    movimiento = Movimiento.objects.get(bien__codigo="DEP-00001", tipo=Movimiento.Tipo.PRESTAMO)
    assert "Laura Gómez" in movimiento.detalle


def test_no_se_presta_lo_que_ya_esta_prestado(usuario, docente, bienes) -> None:
    _prestar(usuario, docente, ["TEC-00001"])

    with pytest.raises(ReglaDeNegocio, match="Ya están prestados: TEC-00001"):
        _prestar(usuario, docente, ["TEC-00001", "TEC-00002"])

    assert PrestamoItem.objects.count() == 1


@pytest.mark.parametrize(
    ("codigos", "horas", "mensaje"),
    [
        ([], 2, "al menos un código"),
        (["TEC-00001", "TEC-00001"], 2, "repetidos"),
        (["TEC-00001"], -1, "posterior a ahora"),
        (["NO-1"], 2, "No existen"),
    ],
)
def test_prestar_rechaza_solicitudes_invalidas(
    usuario, docente, bienes, codigos, horas, mensaje
) -> None:
    with pytest.raises(ReglaDeNegocio, match=mensaje):
        _prestar(usuario, docente, codigos, horas)


def test_no_se_presta_un_bien_danado(usuario, docente, bienes) -> None:
    Bien.objects.filter(codigo="TEC-00002").update(estado=Bien.Estado.DANADO)

    with pytest.raises(ReglaDeNegocio, match="dañados: TEC-00002"):
        _prestar(usuario, docente, ["TEC-00002"])


def test_no_se_presta_a_persona_inactiva(usuario, docente, bienes) -> None:
    docente.is_active = False

    with pytest.raises(ReglaDeNegocio) as error:
        _prestar(usuario, docente, ["TEC-00001"])

    assert error.value.campo == "solicitante"


def test_devolucion_parcial_deja_el_resto_pendiente(usuario, docente, bienes) -> None:
    prestamo = _prestar(usuario, docente, ["TEC-00001", "TEC-00002"])

    devolver(
        prestamo=prestamo,
        recibido_por=usuario,
        devoluciones=[Devolucion("TEC-00001", Bien.Estado.BUENO, 1)],
    )

    pendientes = prestamo.items.filter(devuelto_en__isnull=True)
    assert [i.bien.codigo for i in pendientes] == ["TEC-00002"]
    _prestar(usuario, docente, ["TEC-00001"])


def test_kit_con_balon_perdido_exige_novedad(usuario, docente, bienes) -> None:
    prestamo = _prestar(usuario, docente, ["DEP-00001"])

    with pytest.raises(ReglaDeNegocio, match="explique la novedad"):
        devolver(
            prestamo=prestamo,
            recibido_por=usuario,
            devoluciones=[Devolucion("DEP-00001", Bien.Estado.BUENO, 9)],
        )


def test_kit_con_balon_perdido_actualiza_piezas_y_kardex(usuario, docente, bienes) -> None:
    prestamo = _prestar(usuario, docente, ["DEP-00001"])

    devolver(
        prestamo=prestamo,
        recibido_por=usuario,
        devoluciones=[Devolucion("DEP-00001", Bien.Estado.REGULAR, 9, "Se perdió un balón")],
    )

    kit = Bien.objects.get(codigo="DEP-00001")
    assert (kit.piezas, kit.estado) == (9, Bien.Estado.REGULAR)
    movimiento = Movimiento.objects.get(bien=kit, tipo=Movimiento.Tipo.DEVOLUCION)
    assert movimiento.detalle.endswith("DEP-00001 (faltan 1): Se perdió un balón")
    assert movimiento.estado == Bien.Estado.REGULAR


def test_devolver_mas_piezas_de_las_prestadas_se_rechaza(usuario, docente, bienes) -> None:
    prestamo = _prestar(usuario, docente, ["DEP-00001"])

    with pytest.raises(ReglaDeNegocio, match="de 0 a 10"):
        devolver(
            prestamo=prestamo,
            recibido_por=usuario,
            devoluciones=[Devolucion("DEP-00001", Bien.Estado.BUENO, 11)],
        )


def test_no_se_devuelve_dos_veces(usuario, docente, bienes) -> None:
    prestamo = _prestar(usuario, docente, ["TEC-00001"])
    devolucion = [Devolucion("TEC-00001", Bien.Estado.BUENO, 1)]
    devolver(prestamo=prestamo, recibido_por=usuario, devoluciones=devolucion)

    with pytest.raises(ReglaDeNegocio, match="No están pendientes"):
        devolver(prestamo=prestamo, recibido_por=usuario, devoluciones=devolucion)

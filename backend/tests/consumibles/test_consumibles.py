import pytest

from apps.consumibles import services
from apps.consumibles.models import Consumible, MovimientoConsumible, Solicitud
from apps.core.exceptions import ReglaDeNegocio
from apps.usuarios.roles import Rol
from tests.conftest import cliente_de

pytestmark = pytest.mark.django_db
URL = "/api/consumibles/"
T = MovimientoConsumible.Tipo


@pytest.fixture
def resmas(usuario, sala) -> Consumible:
    return services.crear_consumible(
        datos={"nombre": "Resma carta", "unidad": "Resma", "ubicacion": sala, "minimo": 10},
        existencia_inicial=12,
        usuario=usuario,
    )


@pytest.fixture
def docente(crear_usuario):
    return crear_usuario("docente1", Rol.DOCENTE, first_name="Ana", last_name="Ruiz")


def test_existencia_inicial_queda_en_el_kardex(resmas) -> None:
    movimiento = resmas.movimientos.get()

    assert resmas.existencia == 12
    assert (movimiento.tipo, movimiento.cantidad, movimiento.existencia) == (T.ENTRADA, 12, 12)


def test_entrada_salida_y_ajuste(resmas, usuario) -> None:
    services.registrar_movimiento(consumible=resmas, tipo=T.ENTRADA, cantidad=8, usuario=usuario)
    services.registrar_movimiento(consumible=resmas, tipo=T.SALIDA, cantidad=5, usuario=usuario)
    ajuste = services.registrar_movimiento(
        consumible=resmas,
        tipo=T.AJUSTE,
        cantidad=13,
        usuario=usuario,
        detalle="Conteo de noviembre",
    )

    resmas.refresh_from_db()
    assert resmas.existencia == 13
    assert (ajuste.cantidad, ajuste.existencia) == (-2, 13)
    assert list(resmas.movimientos.values_list("cantidad", flat=True)) == [-2, -5, 8, 12]


@pytest.mark.parametrize(
    ("tipo", "cantidad", "detalle", "mensaje"),
    [
        (T.SALIDA, 13, "", "Solo hay 12 resma"),
        (T.SALIDA, 0, "", "mayor que cero"),
        (T.AJUSTE, 5, "  ", "Explique el ajuste"),
    ],
)
def test_reglas_de_los_movimientos(resmas, usuario, tipo, cantidad, detalle, mensaje) -> None:
    with pytest.raises(ReglaDeNegocio, match=mensaje):
        services.registrar_movimiento(
            consumible=resmas, tipo=tipo, cantidad=cantidad, usuario=usuario, detalle=detalle
        )
    resmas.refresh_from_db()
    assert resmas.existencia == 12


def test_docente_pide_y_el_almacen_despacha_en_parte(resmas, docente, usuario, sala) -> None:
    marcadores = services.crear_consumible(
        datos={"nombre": "Marcadores", "unidad": "Caja x 12", "ubicacion": sala, "minimo": 2},
        existencia_inicial=3,
        usuario=usuario,
    )
    creada = cliente_de(docente).post(
        f"{URL}solicitudes/",
        {
            "items": [
                {"consumible": resmas.id, "cantidad": 4},
                {"consumible": marcadores.id, "cantidad": 5},
            ]
        },
        format="json",
    )
    assert creada.status_code == 201
    solicitud = creada.json()
    resma_item, marcador_item = solicitud["items"]

    despachada = cliente_de(usuario).post(
        f"{URL}solicitudes/{solicitud['id']}/despachar/",
        {
            "entregas": [
                {"item": resma_item["id"], "cantidad": 4},
                {"item": marcador_item["id"], "cantidad": 3},
            ]
        },
        format="json",
    )

    assert despachada.status_code == 200
    assert despachada.json()["estado"] == "despachada"
    assert [i["entregada"] for i in despachada.json()["items"]] == [4, 3]
    resmas.refresh_from_db()
    marcadores.refresh_from_db()
    assert (resmas.existencia, marcadores.existencia) == (8, 0)
    salida = resmas.movimientos.filter(tipo=T.SALIDA).get()
    assert (salida.receptor, salida.solicitud_id) == (docente, solicitud["id"])


def test_no_se_entrega_mas_de_lo_pedido_ni_se_despacha_dos_veces(resmas, docente, usuario) -> None:
    solicitud = services.solicitar(solicitante=docente, pedidos=[services.Pedido(resmas, 2)])
    item = solicitud.items.get()

    with pytest.raises(ReglaDeNegocio, match="se pidieron 2"):
        services.despachar(solicitud=solicitud, usuario=usuario, entregas={item.id: 3})
    services.despachar(solicitud=solicitud, usuario=usuario, entregas={item.id: 2})
    with pytest.raises(ReglaDeNegocio, match="ya está despachada"):
        services.rechazar(solicitud=solicitud, usuario=usuario, motivo="tarde")


def test_rechazo_exige_motivo_y_no_mueve_existencias(resmas, docente, usuario) -> None:
    solicitud = services.solicitar(solicitante=docente, pedidos=[services.Pedido(resmas, 2)])

    with pytest.raises(ReglaDeNegocio, match="motivo"):
        services.rechazar(solicitud=solicitud, usuario=usuario, motivo=" ")
    services.rechazar(solicitud=solicitud, usuario=usuario, motivo="Hay de sobra en el aula")

    solicitud.refresh_from_db()
    resmas.refresh_from_db()
    assert solicitud.estado == Solicitud.Estado.RECHAZADA
    assert resmas.existencia == 12


def test_permisos_y_cada_docente_ve_solo_lo_suyo(resmas, docente, crear_usuario, usuario) -> None:
    otro = crear_usuario("docente2", Rol.DOCENTE)
    services.solicitar(solicitante=docente, pedidos=[services.Pedido(resmas, 1)])
    services.solicitar(solicitante=otro, pedidos=[services.Pedido(resmas, 1)])
    cliente = cliente_de(docente)

    assert cliente.get(f"{URL}solicitudes/").json()["count"] == 1
    assert cliente_de(usuario).get(f"{URL}solicitudes/").json()["count"] == 2
    assert cliente.get(URL).status_code == 200
    assert (
        cliente.post(
            f"{URL}{resmas.id}/movimiento/", {"tipo": "entrada", "cantidad": 1}
        ).status_code
        == 403
    )
    pendiente = Solicitud.objects.filter(solicitante=docente).get()
    assert (
        cliente.post(
            f"{URL}solicitudes/{pendiente.id}/despachar/", {"entregas": []}, format="json"
        ).status_code
        == 403
    )


def test_listado_con_estado_y_resumen(resmas, usuario, sala, api) -> None:
    services.crear_consumible(
        datos={"nombre": "Tóner", "unidad": "Unidad", "ubicacion": sala, "minimo": 2},
        existencia_inicial=0,
        usuario=usuario,
    )

    por_pedir = api.get(URL, {"estado": "por_pedir"}).json()["results"]
    resumen = api.get(f"{URL}resumen/").json()

    assert [(c["nombre"], c["estado_nombre"]) for c in por_pedir] == [("Tóner", "Agotado")]
    assert resumen == {"total": 2, "por_pedir": 1, "agotados": 1, "solicitudes_pendientes": 0}


def test_crear_consumible_por_api_con_existencia_inicial(api, sala) -> None:
    respuesta = api.post(
        URL,
        {
            "nombre": "Guantes",
            "unidad": "Caja x 100",
            "ubicacion": sala.id,
            "minimo": 3,
            "existencia_inicial": 2,
        },
        format="json",
    )

    assert respuesta.status_code == 201
    assert (respuesta.json()["existencia"], respuesta.json()["estado_nombre"]) == (
        2,
        "Bajo el mínimo",
    )

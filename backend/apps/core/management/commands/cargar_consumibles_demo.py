"""Consumibles de demostración: papelería, aseo, laboratorio y deportes, con meses de consumo
y solicitudes pendientes, despachadas y rechazadas. Corre una sola vez, después de cargar_demo."""

import random
from datetime import timedelta

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.utils import timezone

from apps.consumibles import services
from apps.consumibles.models import Consumible, MovimientoConsumible, Solicitud
from apps.inventario.models import Ubicacion

G = Consumible.Grupo
T = MovimientoConsumible.Tipo

# nombre, grupo, unidad, ubicación, mínimo, compra inicial, consumo por mes
CATALOGO = [
    ("Resma de papel carta", G.PAPELERIA, "Resma", "Bodega general", 10, 40, 7),
    ("Resma de papel oficio", G.PAPELERIA, "Resma", "Bodega general", 4, 12, 1),
    ("Marcadores borrables", G.PAPELERIA, "Caja x 12", "Bodega general", 5, 30, 2),
    ("Tóner impresora de rectoría", G.PAPELERIA, "Unidad", "Bodega general", 2, 6, 1),
    ("Pegante en barra", G.PAPELERIA, "Unidad", "Bodega general", 20, 90, 9),
    ("Tiza blanca", G.PAPELERIA, "Caja x 100", "Bodega general", 6, 20, 2),
    ("Cartulina en pliegos", G.PAPELERIA, "Paquete x 50", "Bodega general", 3, 14, 1),
    ("Jabón líquido", G.ASEO, "Galón", "Bodega general", 4, 24, 2),
    ("Papel higiénico", G.ASEO, "Paca x 48", "Bodega general", 3, 22, 2),
    ("Guantes de nitrilo", G.LABORATORIO, "Caja x 100", "Laboratorio de ciencias", 3, 12, 1),
    ("Alcohol antiséptico", G.LABORATORIO, "Galón", "Laboratorio de ciencias", 2, 10, 1),
    ("Tubos de ensayo", G.LABORATORIO, "Caja x 24", "Laboratorio de ciencias", 2, 8, 0),
    ("Balón de voleibol", G.DEPORTES, "Unidad", "Bodega de deportes", 4, 6, 0),
    ("Conos de señalización", G.DEPORTES, "Paquete x 10", "Bodega de deportes", 2, 5, 0),
]

DOCENTES = ["lgomez", "cperez", "mrodriguez", "jtorres", "aramirez", "dcastro", "pvargas"]


class Command(BaseCommand):
    help = "Carga consumibles de demostración. Corre una sola vez, después de cargar_demo."

    @transaction.atomic
    def handle(self, *args, **opciones) -> None:
        modelo = get_user_model()
        if not modelo.objects.filter(username="almacen.demo").exists():
            raise CommandError("Primero corra cargar_demo.")
        if Consumible.objects.exists():
            raise CommandError("Ya hay consumibles cargados.")

        demo = modelo.objects.get(username="almacen.demo")
        docentes = list(modelo.objects.filter(username__in=DOCENTES).order_by("username"))
        if not docentes:
            raise CommandError("No hay docentes de la demo.")
        azar = random.Random(2026)
        ahora = timezone.now()

        consumibles = {}
        for nombre, grupo, unidad, lugar, minimo, inicial, mensual in CATALOGO:
            ubicacion = Ubicacion.objects.filter(nombre=lugar).first()
            if ubicacion is None:
                raise CommandError(f"Falta la ubicación «{lugar}» de la demo.")
            consumible = services.crear_consumible(
                datos={
                    "nombre": nombre,
                    "grupo": grupo,
                    "unidad": unidad,
                    "ubicacion": ubicacion,
                    "minimo": minimo,
                },
                existencia_inicial=inicial,
                usuario=demo,
            )
            consumible.movimientos.update(fecha=ahora - timedelta(days=175))
            consumibles[nombre] = (consumible, mensual)

        # Seis meses de entregas a docentes, con fecha atrás para que el reporte tenga historia.
        for dias in range(160, 0, -20):
            for consumible, mensual in consumibles.values():
                if not mensual:
                    continue
                cantidad = min(
                    consumible.existencia, max(1, azar.randint(mensual - 1, mensual + 1))
                )
                if cantidad <= 0:
                    continue
                movimiento = services.registrar_movimiento(
                    consumible=consumible,
                    tipo=T.SALIDA,
                    cantidad=cantidad,
                    usuario=demo,
                    receptor=azar.choice(docentes),
                    detalle="Entrega en ventanilla",
                )
                MovimientoConsumible.objects.filter(pk=movimiento.pk).update(
                    fecha=ahora - timedelta(days=dias, hours=azar.randint(1, 8))
                )
        # Una compra a mitad de año para el papel, que se gasta rápido.
        resma = consumibles["Resma de papel carta"][0]
        compra = services.registrar_movimiento(
            consumible=resma, tipo=T.ENTRADA, cantidad=20, usuario=demo, detalle="Factura FE-4410"
        )
        MovimientoConsumible.objects.filter(pk=compra.pk).update(fecha=ahora - timedelta(days=90))

        def pedido(nombre: str, cantidad: int) -> services.Pedido:
            return services.Pedido(consumibles[nombre][0], cantidad)

        por_usuario = {d.username: d for d in docentes}
        despachada = services.solicitar(
            solicitante=por_usuario.get("pvargas", docentes[0]),
            pedidos=[pedido("Pegante en barra", 6), pedido("Cartulina en pliegos", 1)],
            observaciones="Taller de manualidades de 4.º",
        )
        services.despachar(
            solicitud=despachada,
            usuario=demo,
            # Se entrega lo que haya: si algo se acabó, el despacho queda parcial.
            entregas={
                i.id: min(i.cantidad, i.consumible.existencia)
                for i in despachada.items.select_related("consumible")
            },
        )
        rechazada = services.solicitar(
            solicitante=por_usuario.get("jtorres", docentes[0]),
            pedidos=[pedido("Tóner impresora de rectoría", 1)],
            observaciones="Para la impresora de la sala de sistemas",
        )
        services.rechazar(
            solicitud=rechazada,
            usuario=demo,
            motivo="El tóner es solo para la impresora de rectoría",
        )
        services.solicitar(
            solicitante=por_usuario.get("lgomez", docentes[0]),
            pedidos=[pedido("Marcadores borrables", 2), pedido("Resma de papel carta", 3)],
            observaciones="Evaluaciones de final de periodo",
        )
        services.solicitar(
            solicitante=por_usuario.get("dcastro", docentes[0]),
            pedidos=[pedido("Guantes de nitrilo", 1), pedido("Alcohol antiséptico", 1)],
            observaciones="Práctica de laboratorio de 9.º",
        )
        Solicitud.objects.filter(pk=despachada.pk).update(creada=ahora - timedelta(days=3))
        Solicitud.objects.filter(pk=rechazada.pk).update(creada=ahora - timedelta(days=2))

        por_pedir = sum(1 for c, _ in consumibles.values() if c.existencia <= c.minimo)
        self.stdout.write(
            self.style.SUCCESS(f"Consumibles: {len(consumibles)} artículos, {por_pedir} por pedir.")
        )

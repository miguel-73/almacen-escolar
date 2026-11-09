"""Mantenimientos de demostración: preventivos de los equipos de tecnología, algunos correctivos
ya cerrados con su costo, uno en curso y un par atrasados. Corre una sola vez."""

from datetime import timedelta
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.utils import timezone

from apps.inventario.models import Bien
from apps.mantenimientos import services
from apps.mantenimientos.models import Mantenimiento
from apps.prestamos.models import PrestamoItem

T = Mantenimiento.Tipo

# (prefijo de categoría, tipo, descripción, técnico, cada_meses, costo, días atrás, estado final)
CERRADOS = [
    (
        "TEC",
        T.PREVENTIVO,
        "Limpieza interna y cambio de pasta térmica",
        "Soporte TIC Meta",
        6,
        "85000",
        150,
        "bueno",
    ),
    (
        "TEC",
        T.PREVENTIVO,
        "Limpieza interna y cambio de pasta térmica",
        "Soporte TIC Meta",
        6,
        "85000",
        148,
        "bueno",
    ),
    (
        "TEC",
        T.CORRECTIVO,
        "No enciende: revisar fuente de poder",
        "Soporte TIC Meta",
        None,
        "240000",
        95,
        "regular",
    ),
    (
        "TEC",
        T.CORRECTIVO,
        "Pantalla con líneas verticales",
        "Electrónica Llanos",
        None,
        "380000",
        60,
        "bueno",
    ),
    (
        "LAB",
        T.PREVENTIVO,
        "Calibración y limpieza de lentes",
        "Óptica Científica",
        12,
        "120000",
        120,
        "bueno",
    ),
    (
        "MUS",
        T.CORRECTIVO,
        "Cambio de cuerdas y ajuste del mástil",
        "Taller musical Villavo",
        None,
        "65000",
        40,
        "bueno",
    ),
    (
        "MOB",
        T.CORRECTIVO,
        "Soldadura de la estructura de la silla",
        "Metalmecánica Sur",
        None,
        "35000",
        25,
        "bueno",
    ),
    (
        "DEP",
        T.CORRECTIVO,
        "Cambio de red de la cancha de voleibol",
        "Almacén deportivo",
        None,
        "90000",
        15,
        "bueno",
    ),
]
ABIERTOS = [
    ("TEC", T.PREVENTIVO, "Actualización del sistema y antivirus", "Soporte TIC Meta", 6, -12),
    (
        "TEC",
        T.PREVENTIVO,
        "Limpieza del videobeam y cambio de filtro",
        "Electrónica Llanos",
        12,
        -5,
    ),
    ("TEC", T.PREVENTIVO, "Revisión de baterías de las tabletas", "Soporte TIC Meta", 6, 9),
    ("LAB", T.PREVENTIVO, "Calibración de la balanza analítica", "Óptica Científica", 12, 21),
    ("MUS", T.PREVENTIVO, "Afinación del piano", "Taller musical Villavo", 6, 35),
    ("TEC", T.CORRECTIVO, "El teclado tiene teclas que no responden", "", None, 3),
]


class Command(BaseCommand):
    help = "Carga mantenimientos de demostración (cerrados, en curso, atrasados y por venir)."

    def _bien(self, prefijo: str, usados: set[int]) -> Bien:
        prestados = PrestamoItem.objects.filter(devuelto_en__isnull=True).values("bien")
        bien = (
            Bien.objects.filter(activo=True, categoria__prefijo=prefijo)
            .exclude(pk__in=prestados)
            .exclude(pk__in=usados)
            .order_by("codigo")
            .first()
        )
        if bien is None:
            bien = (
                Bien.objects.filter(activo=True)
                .exclude(pk__in=prestados)
                .exclude(pk__in=usados)
                .first()
            )
        if bien is None:
            raise CommandError("No hay bienes libres para la demo.")
        usados.add(bien.pk)
        return bien

    @transaction.atomic
    def handle(self, *args, **opciones) -> None:
        modelo = get_user_model()
        demo = modelo.objects.filter(username="almacen.demo").first()
        if demo is None:
            raise CommandError("Primero corra cargar_demo.")
        if Mantenimiento.objects.exists():
            raise CommandError("Ya hay mantenimientos cargados.")
        hoy = timezone.localdate()
        ahora = timezone.now()
        usados: set[int] = set()

        for prefijo, tipo, descripcion, tecnico, cada, costo, dias, final in CERRADOS:
            bien = self._bien(prefijo, usados)
            m = services.programar(
                bien=bien,
                tipo=tipo,
                fecha_programada=hoy - timedelta(days=dias),
                descripcion=descripcion,
                tecnico=tecnico,
                cada_meses=cada,
                usuario=demo,
            )
            services.iniciar(mantenimiento=m, usuario=demo)
            services.terminar(
                mantenimiento=m,
                usuario=demo,
                resultado="Trabajo realizado y equipo probado.",
                estado_final=final,
                costo=Decimal(costo),
            )
            # Las fechas reales de la demo: entró el día programado y salió dos días después.
            Mantenimiento.objects.filter(pk=m.pk).update(
                iniciado_en=ahora - timedelta(days=dias),
                terminado_en=ahora - timedelta(days=dias - 2),
            )

        for prefijo, tipo, descripcion, tecnico, cada, dias in ABIERTOS:
            services.programar(
                bien=self._bien(prefijo, usados),
                tipo=tipo,
                fecha_programada=hoy + timedelta(days=dias),
                descripcion=descripcion,
                tecnico=tecnico,
                cada_meses=cada,
                usuario=demo,
            )

        en_curso = Mantenimiento.objects.filter(tipo=T.CORRECTIVO, estado="programado").first()
        if en_curso:
            services.iniciar(mantenimiento=en_curso, usuario=demo)
        cancelado = services.programar(
            bien=self._bien("TEC", usados),
            tipo=T.CORRECTIVO,
            fecha_programada=hoy - timedelta(days=30),
            descripcion="Mouse dañado",
            usuario=demo,
        )
        services.cancelar(
            mantenimiento=cancelado, motivo="Se reemplazó el mouse con uno de la bodega."
        )
        self.stdout.write(
            self.style.SUCCESS(
                f"Cargados {Mantenimiento.objects.count()} mantenimientos de demostración."
            )
        )

"""Bajas de demostración: pupitres y un video beam dañados, y un kit perdido.
Corre una sola vez, después de cargar_demo y ampliar_demo."""

from datetime import timedelta

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.utils import timezone

from apps.bajas.models import Baja
from apps.bajas.services import dar_de_baja
from apps.inventario.models import Bien
from apps.prestamos.models import PrestamoItem


def _disponibles(nombre: str, estado: str | None = None, cantidad: int = 1) -> list[str]:
    """Códigos activos, sin préstamo abierto, del nombre (y estado) pedidos."""
    prestados = PrestamoItem.objects.filter(devuelto_en__isnull=True).values("bien")
    bienes = Bien.objects.filter(nombre=nombre, activo=True).exclude(pk__in=prestados)
    if estado:
        bienes = bienes.filter(estado=estado)
    return list(bienes.order_by("codigo").values_list("codigo", flat=True)[:cantidad])


class Command(BaseCommand):
    help = "Carga dos actas de baja de demostración. Corre una sola vez."

    @transaction.atomic
    def handle(self, *args, **opciones) -> None:
        modelo = get_user_model()
        if not modelo.objects.filter(username="almacen.demo").exists():
            raise CommandError("Primero corra cargar_demo.")
        if Baja.objects.exists():
            raise CommandError("Ya hay bajas cargadas.")
        demo = modelo.objects.get(username="almacen.demo")
        hoy = timezone.localdate()

        danados = _disponibles("Pupitre unipersonal", Bien.Estado.DANADO, 2) + _disponibles(
            "Video beam", Bien.Estado.DANADO
        )
        perdidos = _disponibles("Kit conos de entrenamiento")
        if not danados or not perdidos:
            raise CommandError("Faltan bienes de la demo para dar de baja (corra ampliar_demo).")

        dar_de_baja(
            fecha=hoy - timedelta(days=40),
            motivo=Baja.Motivo.PERDIDA,
            descripcion="El kit no regresó de los juegos intercolegiados. Se hizo la búsqueda "
            "en la bodega de deportes y en el coliseo sin resultado.",
            autorizada_por="Rectoría · Acta de comité de inventarios 03 de 2026",
            codigos=perdidos,
            usuario=demo,
        )
        dar_de_baja(
            fecha=hoy - timedelta(days=6),
            motivo=Baja.Motivo.DANO,
            descripcion="Pupitres con la estructura partida y video beam con la tarjeta "
            "principal quemada. El técnico certificó que la reparación cuesta más que reponerlos.",
            autorizada_por="Rectoría · Acta de comité de inventarios 05 de 2026",
            codigos=danados,
            usuario=demo,
        )
        self.stdout.write(
            self.style.SUCCESS(f"Bajas: 2 actas, {len(danados) + len(perdidos)} bienes.")
        )

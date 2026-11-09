"""Asignaciones de demostración: convierte los responsables de la demo en actas de entrega
(con fecha de inicio de año) y deja una devolución parcial. Corre una sola vez."""

from datetime import timedelta

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.utils import timezone

from apps.asignaciones import services
from apps.asignaciones.models import Asignacion
from apps.inventario.models import Bien
from apps.prestamos.models import PrestamoItem

OBSERVACIONES = {
    "jtorres": "Sala de sistemas 1: equipos de la clase de tecnología",
    "aramirez": "Tabletas y portátiles del proyecto de lectura digital",
    "dcastro": "Mobiliario del aula 10A",
    "mrodriguez": "Microscopios y mobiliario del laboratorio y el aula 11B",
    "pvargas": "Instrumentos de la sala de música",
    "cperez": "Kits deportivos de educación física",
    "lgomez": "Estanterías de la biblioteca",
}


class Command(BaseCommand):
    help = "Carga actas de entrega de demostración a partir de los responsables de la demo."

    @transaction.atomic
    def handle(self, *args, **opciones) -> None:
        modelo = get_user_model()
        if not modelo.objects.filter(username="almacen.demo").exists():
            raise CommandError("Primero corra cargar_demo.")
        if Asignacion.objects.exists():
            raise CommandError("Ya hay asignaciones cargadas.")
        demo = modelo.objects.get(username="almacen.demo")
        prestados = PrestamoItem.objects.filter(devuelto_en__isnull=True).values("bien")
        inicio_de_anio = timezone.localdate() - timedelta(days=130)

        creadas = []
        for usuario, nota in OBSERVACIONES.items():
            persona = modelo.objects.filter(username=usuario).first()
            if persona is None:
                continue
            codigos = list(
                Bien.objects.filter(responsable=persona, activo=True)
                .exclude(pk__in=prestados)
                .order_by("codigo")
                .values_list("codigo", flat=True)
            )
            if not codigos:
                continue
            asignacion = services.asignar(
                persona=persona,
                codigos=codigos,
                usuario=demo,
                fecha=inicio_de_anio,
                observaciones=nota,
            )
            creadas.append(asignacion)

        # Paula devuelve una guitarra con una cuerda rota: queda parcial.
        musica = next((a for a in creadas if a.persona.username == "pvargas"), None)
        if musica:
            guitarra = musica.items.filter(bien__nombre="Guitarra acústica").first()
            if guitarra:
                services.recibir(
                    asignacion=musica,
                    recibido_por=demo,
                    recibidos=[
                        services.Recibido(
                            guitarra.bien.codigo, Bien.Estado.REGULAR, "Llegó con una cuerda rota"
                        )
                    ],
                )
        total = sum(a.items.count() for a in creadas)
        self.stdout.write(
            self.style.SUCCESS(f"Asignaciones: {len(creadas)} actas, {total} bienes.")
        )

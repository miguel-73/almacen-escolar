"""Lo que corre en cada despliegue después de migrar: crea el primer administrador si falta y,
si se pide con CARGAR_DEMO=1 y la base está vacía, carga la demostración. Es idempotente."""

import os

from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.core.management.base import BaseCommand

from apps.inventario.models import Bien


class Command(BaseCommand):
    help = (
        "Prepara una base de producción: primer administrador y, opcional, datos de demostración."
    )

    def handle(self, *args, **opciones) -> None:
        usuario = os.environ.get("ADMIN_USUARIO", "").strip()
        clave = os.environ.get("ADMIN_CLAVE", "")
        modelo = get_user_model()
        if usuario and clave and not modelo.objects.filter(username=usuario).exists():
            modelo.objects.create_superuser(
                username=usuario, email=os.environ.get("ADMIN_CORREO", ""), password=clave
            )
            self.stdout.write(self.style.SUCCESS(f"Administrador {usuario} creado."))
        elif usuario and clave and os.environ.get("ADMIN_RESETEAR") == "1":
            # Para recuperar el acceso: pone la clave de ADMIN_CLAVE y todos los permisos.
            admin = modelo.objects.get(username=usuario)
            admin.set_password(clave)
            admin.is_superuser = admin.is_staff = admin.is_active = True
            admin.save()
            self.stdout.write(self.style.SUCCESS(f"Clave y permisos de {usuario} restablecidos."))
        elif usuario:
            self.stdout.write(f"El administrador {usuario} ya existe; no se cambia.")

        if os.environ.get("CARGAR_DEMO") == "1" and not Bien.objects.exists():
            for comando in (
                "cargar_demo",
                "ampliar_demo",
                "cargar_consumibles_demo",
                "cargar_bajas_demo",
                "cargar_asignaciones_demo",
                "cargar_mantenimientos_demo",
            ):
                call_command(comando)
            self.stdout.write(self.style.SUCCESS("Datos de demostración cargados."))

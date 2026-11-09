"""Datos de demostración: un colegio con dotación de portátiles, kits deportivos y préstamos."""

from datetime import timedelta
from decimal import Decimal

from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.utils import timezone

from apps.inventario.models import Bien, Categoria, Entrada, Marca, Sede, Ubicacion
from apps.inventario.services import ItemEntrada, registrar_entrada
from apps.prestamos.models import Prestamo
from apps.prestamos.services import Devolucion, devolver, prestar
from apps.usuarios.roles import Rol
from apps.usuarios.services import asignar_rol

DOCENTES = [
    ("lgomez", "Laura", "Gómez"),
    ("cperez", "Carlos", "Pérez"),
    ("mrodriguez", "Marta", "Rodríguez"),
    ("jtorres", "Jorge", "Torres"),
]

# Quién responde por cada grupo de bienes (inicio del nombre del bien -> usuario).
RESPONSABLES = {"Portátil": "jtorres", "Kit": "cperez", "Microscopio": "mrodriguez"}


def asignar_responsables_demo() -> int:
    """Pone responsable a los portátiles, kits deportivos y microscopios de la demo."""
    modelo = get_user_model()
    total = 0
    for nombre, usuario in RESPONSABLES.items():
        responsable = modelo.objects.get(username=usuario)
        total += Bien.objects.filter(nombre__startswith=nombre, responsable__isnull=True).update(
            responsable=responsable
        )
    return total


class Command(BaseCommand):
    help = "Carga datos de demostración. Solo corre sobre una base sin bienes."

    @transaction.atomic
    def handle(self, *args, **opciones) -> None:
        if Bien.objects.exists():
            raise CommandError("La base ya tiene bienes. La demo solo se carga en una base vacía.")

        usuario_demo = self._usuario_demo()
        docentes = self._docentes()
        cat = self._categorias()
        marcas = {n: Marca.objects.get_or_create(nombre=n)[0] for n in ["Lenovo", "Epson", "Golty"]}
        ubi = self._ubicaciones()
        hoy = timezone.localdate()

        registrar_entrada(
            usuario=usuario_demo,
            tipo=Entrada.Tipo.DOTACION_SED,
            fecha=hoy - timedelta(days=20),
            origen="Secretaría de Educación",
            documento_referencia="Acta 0457",
            items=[
                ItemEntrada(
                    nombre="Portátil",
                    categoria=cat["TEC"],
                    ubicacion=ubi["sistemas"],
                    cantidad=10,
                    marca=marcas["Lenovo"],
                    modelo="ThinkPad E14",
                    valor_unitario=Decimal("2350000"),
                    seriales=[f"PF4K{n:04d}" for n in range(1, 11)],
                ),
                ItemEntrada(
                    nombre="Video beam",
                    categoria=cat["TEC"],
                    ubicacion=ubi["bodega"],
                    cantidad=2,
                    marca=marcas["Epson"],
                    modelo="PowerLite X49",
                    valor_unitario=Decimal("1890000"),
                ),
            ],
        )
        registrar_entrada(
            usuario=usuario_demo,
            tipo=Entrada.Tipo.COMPRA,
            fecha=hoy - timedelta(days=12),
            origen="Deportes El Campeón SAS",
            documento_referencia="Factura FE-2231",
            items=[
                ItemEntrada(
                    nombre="Kit fútbol",
                    categoria=cat["DEP"],
                    ubicacion=ubi["deportes"],
                    cantidad=2,
                    piezas=10,
                    marca=marcas["Golty"],
                    especificaciones="10 balones número 5 en maleta",
                    valor_unitario=Decimal("650000"),
                ),
                ItemEntrada(
                    nombre="Kit conos de entrenamiento",
                    categoria=cat["DEP"],
                    ubicacion=ubi["deportes"],
                    piezas=20,
                    valor_unitario=Decimal("120000"),
                ),
            ],
        )
        registrar_entrada(
            usuario=usuario_demo,
            tipo=Entrada.Tipo.DONACION,
            fecha=hoy - timedelta(days=5),
            origen="Asociación de Padres de Familia",
            items=[
                ItemEntrada(
                    nombre="Microscopio óptico",
                    categoria=cat["LAB"],
                    ubicacion=ubi["laboratorio"],
                    cantidad=4,
                    valor_unitario=Decimal("780000"),
                ),
            ],
        )
        Bien.objects.filter(codigo="TEC-00012").update(estado=Bien.Estado.DANADO)
        Bien.objects.filter(codigo="LAB-00003").update(estado=Bien.Estado.REGULAR)

        ahora = timezone.now()
        prestar(
            solicitante=docentes[0],
            entregado_por=usuario_demo,
            fecha_limite=ahora + timedelta(hours=3),
            codigos=["DEP-00001"],
        )
        vencido = prestar(
            solicitante=docentes[1],
            entregado_por=usuario_demo,
            fecha_limite=ahora + timedelta(hours=1),
            codigos=["TEC-00001", "TEC-00002", "TEC-00003"],
            observaciones="Clase de informática de 8.º",
        )
        Prestamo.objects.filter(pk=vencido.pk).update(
            fecha_prestamo=ahora - timedelta(days=2), fecha_limite=ahora - timedelta(days=1)
        )
        cerrado = prestar(
            solicitante=docentes[2],
            entregado_por=usuario_demo,
            fecha_limite=ahora + timedelta(hours=2),
            codigos=["DEP-00002"],
        )
        devolver(
            prestamo=cerrado,
            recibido_por=usuario_demo,
            devoluciones=[Devolucion("DEP-00002", Bien.Estado.BUENO, 9, "Se perdió un balón")],
        )
        asignar_responsables_demo()
        self.stdout.write(self.style.SUCCESS(f"Demo cargada: {Bien.objects.count()} bienes."))

    def _usuario_demo(self):
        """Almacenista de prueba. Con DEMO_CLAVE puede entrar; sin ella queda sin acceso
        (los datos de demostración igual quedan a su nombre)."""
        clave = getattr(settings, "DEMO_CLAVE", "")
        usuario, _ = get_user_model().objects.get_or_create(
            username="almacen.demo",
            defaults={"first_name": "Almacén", "last_name": "Demo", "is_staff": True},
        )
        if clave:
            usuario.set_password(clave)
        else:
            usuario.set_unusable_password()
        usuario.save()
        asignar_rol(usuario, Rol.ALMACENISTA)
        return usuario

    def _docentes(self):
        modelo = get_user_model()
        docentes = []
        for usuario, nombre, apellido in DOCENTES:
            docente, creado = modelo.objects.get_or_create(
                username=usuario, defaults={"first_name": nombre, "last_name": apellido}
            )
            if creado:
                docente.set_unusable_password()
                docente.save()
            asignar_rol(docente, Rol.DOCENTE)
            docentes.append(docente)
        return docentes

    def _categorias(self) -> dict[str, Categoria]:
        nombres = {"TEC": "Tecnología", "DEP": "Deportes", "LAB": "Laboratorio"}
        return {
            p: Categoria.objects.get_or_create(prefijo=p, defaults={"nombre": n})[0]
            for p, n in nombres.items()
        }

    def _ubicaciones(self) -> dict[str, Ubicacion]:
        sede, _ = Sede.objects.get_or_create(nombre="Sede principal")
        datos = {
            "bodega": ("Bodega general", Ubicacion.Tipo.BODEGA),
            "sistemas": ("Sala de sistemas 1", Ubicacion.Tipo.SALA_SISTEMAS),
            "laboratorio": ("Laboratorio de ciencias", Ubicacion.Tipo.LABORATORIO),
            "deportes": ("Bodega de deportes", Ubicacion.Tipo.BODEGA),
        }
        return {
            clave: Ubicacion.objects.get_or_create(sede=sede, nombre=n, defaults={"tipo": t})[0]
            for clave, (n, t) in datos.items()
        }

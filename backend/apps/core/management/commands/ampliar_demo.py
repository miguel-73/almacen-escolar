"""Más datos de demostración sobre `cargar_demo`: dos sedes, siete meses de entradas,
responsables y préstamos, para que los reportes y sus gráficas tengan qué mostrar."""

from datetime import timedelta
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.contrib.auth.models import AbstractBaseUser
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.utils import timezone

from apps.core.management.commands.cargar_demo import asignar_responsables_demo
from apps.inventario.models import Bien, Categoria, Entrada, Marca, Sede, Ubicacion
from apps.inventario.services import ItemEntrada, registrar_entrada
from apps.prestamos.models import Prestamo, PrestamoItem
from apps.prestamos.services import Devolucion, devolver, prestar
from apps.usuarios.roles import Rol
from apps.usuarios.services import asignar_rol

DOCENTES_NUEVOS = [
    ("aramirez", "Andrea", "Ramírez"),
    ("dcastro", "Diego", "Castro"),
    ("pvargas", "Paula", "Vargas"),
]

T = Ubicacion.Tipo
UBICACIONES = {
    "aula_10a": ("Sede principal", "Aula 10A", T.AULA),
    "aula_11b": ("Sede principal", "Aula 11B", T.AULA),
    "biblioteca": ("Sede principal", "Biblioteca", T.OTRO),
    "rectoria": ("Sede principal", "Rectoría", T.OFICINA),
    "musica": ("Sede principal", "Sala de música", T.AULA),
    "deportes": ("Sede principal", "Bodega de deportes", T.BODEGA),
    "aula_3a": ("Sede B - Primaria", "Aula 3A", T.AULA),
    "aula_5b": ("Sede B - Primaria", "Aula 5B", T.AULA),
    "sistemas_2": ("Sede B - Primaria", "Sala de sistemas 2", T.SALA_SISTEMAS),
}


class Command(BaseCommand):
    help = "Amplía la demo con más bienes, meses de entradas y préstamos. Corre una sola vez."

    @transaction.atomic
    def handle(self, *args, **opciones) -> None:
        modelo = get_user_model()
        if not modelo.objects.filter(username="almacen.demo").exists():
            raise CommandError("Primero corra cargar_demo.")
        if Categoria.objects.filter(prefijo="MOB").exists():
            raise CommandError("La demo ampliada ya está cargada.")

        demo = modelo.objects.get(username="almacen.demo")
        docentes = self._docentes()
        cat = self._categorias()
        marca = {
            n: Marca.objects.get_or_create(nombre=n)[0]
            for n in ["HP", "Samsung", "Yamaha", "Rimax", "Epson"]
        }
        ubi = self._ubicaciones()
        hoy = timezone.localdate()

        def entrada(
            dias: int, tipo: str, origen: str, documento: str, items: list[ItemEntrada]
        ) -> list[Bien]:
            registro = registrar_entrada(
                usuario=demo,
                tipo=tipo,
                fecha=hoy - timedelta(days=dias),
                origen=origen,
                documento_referencia=documento,
                items=items,
            )
            return list(registro.bienes.order_by("codigo"))

        tablets = entrada(
            170,
            Entrada.Tipo.DOTACION_SED,
            "Secretaría de Educación",
            "Acta 0312",
            [
                ItemEntrada(
                    nombre="Tableta",
                    categoria=cat["TEC"],
                    ubicacion=ubi["sistemas_2"],
                    cantidad=15,
                    marca=marca["Samsung"],
                    modelo="Galaxy Tab A9",
                    valor_unitario=Decimal("690000"),
                    seriales=[f"R9TX{n:04d}" for n in range(1, 16)],
                )
            ],
        )
        pupitres = entrada(
            140,
            Entrada.Tipo.COMPRA,
            "Muebles Escolares SAS",
            "Factura FE-1180",
            [
                ItemEntrada(
                    nombre="Pupitre unipersonal",
                    categoria=cat["MOB"],
                    ubicacion=ubi["aula_10a"],
                    cantidad=15,
                    marca=marca["Rimax"],
                    valor_unitario=Decimal("185000"),
                ),
                ItemEntrada(
                    nombre="Pupitre unipersonal",
                    categoria=cat["MOB"],
                    ubicacion=ubi["aula_11b"],
                    cantidad=15,
                    marca=marca["Rimax"],
                    valor_unitario=Decimal("185000"),
                ),
            ],
        )
        estanterias = entrada(
            110,
            Entrada.Tipo.DONACION,
            "Fundación Lectores del Mañana",
            "Carta de donación 22",
            [
                ItemEntrada(
                    nombre="Estantería de biblioteca",
                    categoria=cat["MOB"],
                    ubicacion=ubi["biblioteca"],
                    cantidad=6,
                    valor_unitario=Decimal("420000"),
                )
            ],
        )
        musica = entrada(
            85,
            Entrada.Tipo.COMPRA,
            "Musicales La Clave",
            "Factura FE-0457",
            [
                ItemEntrada(
                    nombre="Guitarra acústica",
                    categoria=cat["MUS"],
                    ubicacion=ubi["musica"],
                    cantidad=4,
                    marca=marca["Yamaha"],
                    modelo="C40",
                    valor_unitario=Decimal("380000"),
                ),
                ItemEntrada(
                    nombre="Teclado electrónico",
                    categoria=cat["MUS"],
                    ubicacion=ubi["musica"],
                    marca=marca["Yamaha"],
                    modelo="PSR-E373",
                    valor_unitario=Decimal("1250000"),
                ),
            ],
        )
        portatiles = entrada(
            60,
            Entrada.Tipo.COMODATO,
            "Computadores para Educar",
            "Contrato de comodato 118",
            [
                ItemEntrada(
                    nombre="Portátil",
                    categoria=cat["TEC"],
                    ubicacion=ubi["aula_5b"],
                    cantidad=8,
                    marca=marca["HP"],
                    modelo="250 G9",
                    valor_unitario=Decimal("1900000"),
                    seriales=[f"5CD{n:05d}" for n in range(1, 9)],
                )
            ],
        )
        oficina = entrada(
            35,
            Entrada.Tipo.COMPRA,
            "Tecnología y Oficina SAS",
            "Factura FE-3301",
            [
                ItemEntrada(
                    nombre="Impresora multifuncional",
                    categoria=cat["TEC"],
                    ubicacion=ubi["rectoria"],
                    marca=marca["HP"],
                    modelo="Smart Tank 580",
                    valor_unitario=Decimal("1450000"),
                ),
                ItemEntrada(
                    nombre="Video beam",
                    categoria=cat["TEC"],
                    ubicacion=ubi["aula_3a"],
                    cantidad=2,
                    marca=marca["Epson"],
                    modelo="PowerLite X49",
                    valor_unitario=Decimal("1890000"),
                ),
            ],
        )
        entrada(
            15,
            Entrada.Tipo.DONACION,
            "Asociación de Padres de Familia",
            "Acta de entrega 07",
            [
                ItemEntrada(
                    nombre="Kit baloncesto",
                    categoria=cat["DEP"],
                    ubicacion=ubi["deportes"],
                    cantidad=2,
                    piezas=6,
                    especificaciones="6 balones número 7 en maleta",
                    valor_unitario=Decimal("380000"),
                )
            ],
        )

        self._estados(
            danados=[pupitres[3], pupitres[17], tablets[9]],
            regulares=[pupitres[8], tablets[2], musica[1]],
        )
        andrea, diego, paula = docentes
        self._responsables(
            {
                andrea: tablets + portatiles,
                diego: pupitres[:15],
                paula: musica,
                modelo.objects.get(username="lgomez"): estanterias,
                modelo.objects.get(username="mrodriguez"): pupitres[15:],
            }
        )
        asignar_responsables_demo()
        self._prestamos(demo, docentes, tablets, musica, portatiles, oficina)
        self.stdout.write(
            self.style.SUCCESS(f"Demo ampliada: {Bien.objects.count()} bienes en total.")
        )

    def _docentes(self) -> list[AbstractBaseUser]:
        modelo = get_user_model()
        docentes = []
        for usuario, nombre, apellido in DOCENTES_NUEVOS:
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
        nombres = {"TEC": "Tecnología", "DEP": "Deportes", "MOB": "Mobiliario", "MUS": "Música"}
        return {
            p: Categoria.objects.get_or_create(prefijo=p, defaults={"nombre": n})[0]
            for p, n in nombres.items()
        }

    def _ubicaciones(self) -> dict[str, Ubicacion]:
        resultado = {}
        for clave, (sede_nombre, nombre, tipo) in UBICACIONES.items():
            sede, _ = Sede.objects.get_or_create(nombre=sede_nombre)
            resultado[clave] = Ubicacion.objects.get_or_create(
                sede=sede, nombre=nombre, defaults={"tipo": tipo}
            )[0]
        return resultado

    def _estados(self, *, danados: list[Bien], regulares: list[Bien]) -> None:
        Bien.objects.filter(pk__in=[b.pk for b in danados]).update(estado=Bien.Estado.DANADO)
        Bien.objects.filter(pk__in=[b.pk for b in regulares]).update(estado=Bien.Estado.REGULAR)

    def _responsables(self, asignacion: dict[AbstractBaseUser, list[Bien]]) -> None:
        for persona, bienes in asignacion.items():
            Bien.objects.filter(pk__in=[b.pk for b in bienes]).update(responsable=persona)

    def _prestamos(self, demo, docentes, tablets, musica, portatiles, oficina) -> None:
        andrea, diego, paula = docentes
        lgomez = get_user_model().objects.get(username="lgomez")
        jtorres = get_user_model().objects.get(username="jtorres")
        ahora = timezone.now()

        def con_fechas(
            prestamo: Prestamo, hace_dias: int, vence_en_dias: int, devuelto_hace_dias: int = 0
        ) -> None:
            Prestamo.objects.filter(pk=prestamo.pk).update(
                fecha_prestamo=ahora - timedelta(days=hace_dias),
                fecha_limite=ahora + timedelta(days=vence_en_dias),
            )
            if devuelto_hace_dias:
                PrestamoItem.objects.filter(prestamo=prestamo).update(
                    devuelto_en=ahora - timedelta(days=devuelto_hace_dias)
                )

        def pedir(persona, bienes: list[Bien], nota: str = "") -> Prestamo:
            return prestar(
                solicitante=persona,
                entregado_por=demo,
                fecha_limite=ahora + timedelta(hours=4),
                codigos=[b.codigo for b in bienes],
                observaciones=nota,
            )

        con_fechas(pedir(diego, tablets[10:15], "Proyecto de lectura 3.º"), 8, -5)
        con_fechas(pedir(paula, musica[2:4], "Ensayo izada de bandera"), 6, -2)
        con_fechas(pedir(lgomez, portatiles[4:8], "Taller de ofimática"), 1, 2)
        prestado = pedir(jtorres, [oficina[1]], "Reunión de padres")
        devolver(
            prestamo=prestado,
            recibido_por=demo,
            devoluciones=[Devolucion(oficina[1].codigo, Bien.Estado.BUENO, 1)],
        )
        con_fechas(prestado, 20, -19, devuelto_hace_dias=20)
        prestado = pedir(andrea, [musica[4]], "Clase de música 5.º")
        devolver(
            prestamo=prestado,
            recibido_por=demo,
            devoluciones=[
                Devolucion(musica[4].codigo, Bien.Estado.REGULAR, 1, "Tecla do central pegada")
            ],
        )
        con_fechas(prestado, 12, -10, devuelto_hace_dias=11)

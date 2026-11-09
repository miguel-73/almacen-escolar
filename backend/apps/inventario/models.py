from django.conf import settings
from django.db import models


class Categoria(models.Model):
    """Tipo de bien. El prefijo encabeza el código de cada bien de la categoría (TEC-00001)."""

    nombre = models.CharField(max_length=100, unique=True)
    prefijo = models.CharField(max_length=5, unique=True)
    activo = models.BooleanField(default=True)

    class Meta:
        ordering = ["nombre"]

    def __str__(self) -> str:
        return self.nombre


class Marca(models.Model):
    nombre = models.CharField(max_length=100, unique=True)
    activo = models.BooleanField(default=True)

    class Meta:
        ordering = ["nombre"]

    def __str__(self) -> str:
        return self.nombre


class Sede(models.Model):
    nombre = models.CharField(max_length=100, unique=True)
    direccion = models.CharField(max_length=200, blank=True)
    activo = models.BooleanField(default=True)

    class Meta:
        ordering = ["nombre"]

    def __str__(self) -> str:
        return self.nombre


class Ubicacion(models.Model):
    class Tipo(models.TextChoices):
        BODEGA = "bodega", "Bodega"
        AULA = "aula", "Aula"
        LABORATORIO = "laboratorio", "Laboratorio"
        SALA_SISTEMAS = "sala_sistemas", "Sala de sistemas"
        OFICINA = "oficina", "Oficina"
        OTRO = "otro", "Otro"

    sede = models.ForeignKey(Sede, on_delete=models.PROTECT, related_name="ubicaciones")
    nombre = models.CharField(max_length=100)
    tipo = models.CharField(max_length=20, choices=Tipo.choices)
    activo = models.BooleanField(default=True)

    class Meta:
        ordering = ["sede__nombre", "nombre"]
        constraints = [
            models.UniqueConstraint(fields=["sede", "nombre"], name="ubicacion_unica_por_sede"),
        ]

    def __str__(self) -> str:
        return f"{self.sede} / {self.nombre}"


class Consecutivo(models.Model):
    """Último número usado por prefijo. Se bloquea la fila al asignar códigos."""

    prefijo = models.CharField(max_length=5, unique=True)
    ultimo = models.PositiveIntegerField(default=0)

    def __str__(self) -> str:
        return f"{self.prefijo}: {self.ultimo}"


class Entrada(models.Model):
    class Tipo(models.TextChoices):
        COMPRA = "compra", "Compra"
        DONACION = "donacion", "Donación"
        COMODATO = "comodato", "Comodato"
        DOTACION_SED = "dotacion_sed", "Dotación Secretaría de Educación"

    tipo = models.CharField(max_length=20, choices=Tipo.choices)
    fecha = models.DateField()
    origen = models.CharField(max_length=200, help_text="Proveedor, donante o entidad que entrega.")
    documento_referencia = models.CharField(max_length=100, blank=True)
    soporte = models.FileField(upload_to="entradas/%Y/%m/", blank=True)
    observaciones = models.TextField(blank=True)
    registrada_por = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="entradas_registradas"
    )
    creada = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-fecha", "-id"]

    def __str__(self) -> str:
        return f"{self.get_tipo_display()} {self.fecha} - {self.origen}"


class Bien(models.Model):
    class Estado(models.TextChoices):
        BUENO = "bueno", "Bueno"
        REGULAR = "regular", "Regular"
        DANADO = "danado", "Dañado"

    codigo = models.CharField(max_length=20, unique=True)
    nombre = models.CharField(max_length=150)
    categoria = models.ForeignKey(Categoria, on_delete=models.PROTECT, related_name="bienes")
    marca = models.ForeignKey(
        Marca, on_delete=models.PROTECT, related_name="bienes", null=True, blank=True
    )
    modelo = models.CharField(max_length=100, blank=True)
    serial = models.CharField(max_length=100, blank=True)
    especificaciones = models.TextField(blank=True)
    valor = models.DecimalField(max_digits=14, decimal_places=2, default=0)
    piezas = models.PositiveIntegerField(
        default=1, help_text="Piezas que lo componen. Mayor que 1 en kits, como 10 balones."
    )
    estado = models.CharField(max_length=10, choices=Estado.choices, default=Estado.BUENO)
    ubicacion = models.ForeignKey(Ubicacion, on_delete=models.PROTECT, related_name="bienes")
    responsable = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="bienes_a_cargo",
        null=True,
        blank=True,
    )
    entrada = models.ForeignKey(Entrada, on_delete=models.PROTECT, related_name="bienes")
    activo = models.BooleanField(default=True, help_text="Falso cuando el bien se da de baja.")
    foto = models.ImageField(upload_to="bienes/%Y/%m/", blank=True)
    creado = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["codigo"]
        verbose_name_plural = "bienes"
        indexes = [
            models.Index(fields=["categoria", "estado"]),
            models.Index(fields=["ubicacion"]),
        ]

    def __str__(self) -> str:
        return f"{self.codigo} {self.nombre}"


class Movimiento(models.Model):
    """Kardex: cada cambio de un bien queda como una fila nueva. No se edita ni se borra."""

    class Tipo(models.TextChoices):
        INGRESO = "ingreso", "Ingreso"
        TRASLADO = "traslado", "Traslado"
        CAMBIO_ESTADO = "cambio_estado", "Cambio de estado"
        PRESTAMO = "prestamo", "Préstamo"
        DEVOLUCION = "devolucion", "Devolución"
        BAJA = "baja", "Baja"
        ASIGNACION = "asignacion", "Asignación"
        FIN_ASIGNACION = "fin_asignacion", "Devolución de asignación"
        MANTENIMIENTO = "mantenimiento", "Mantenimiento"

    bien = models.ForeignKey(Bien, on_delete=models.PROTECT, related_name="movimientos")
    tipo = models.CharField(max_length=20, choices=Tipo.choices)
    fecha = models.DateTimeField(auto_now_add=True)
    ubicacion_origen = models.ForeignKey(
        Ubicacion, on_delete=models.PROTECT, related_name="+", null=True, blank=True
    )
    ubicacion_destino = models.ForeignKey(
        Ubicacion, on_delete=models.PROTECT, related_name="+", null=True, blank=True
    )
    estado = models.CharField(max_length=10, choices=Bien.Estado.choices)
    detalle = models.CharField(max_length=255, blank=True)
    usuario = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="+"
    )

    class Meta:
        ordering = ["-fecha", "-id"]
        indexes = [models.Index(fields=["bien", "-fecha"])]

    def __str__(self) -> str:
        return f"{self.bien.codigo} {self.get_tipo_display()} {self.fecha:%Y-%m-%d}"

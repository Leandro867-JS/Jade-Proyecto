from django.conf import settings
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.utils.crypto import salted_hmac


class Categoria(models.Model):
    nombre = models.CharField(max_length=100, unique=True)
    descripcion = models.TextField(blank=True, null=True)

    def __str__(self):
        return self.nombre

    class Meta:
        verbose_name_plural = "Categorías"


class Producto(models.Model):
    categoria = models.ForeignKey(Categoria, related_name='productos', on_delete=models.PROTECT)
    nombre = models.CharField(max_length=200)
    descripcion = models.TextField()
    precio_base_usd = models.DecimalField(
        max_digits=10, decimal_places=2, validators=[MinValueValidator(0.01)]
    )
    stock = models.PositiveIntegerField(default=0)
    imagen = models.ImageField(upload_to='productos/', blank=True, null=True)
    disponible = models.BooleanField(default=True)
    fecha_creacion = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-fecha_creacion']

    def __str__(self):
        return self.nombre


class ReservaAlquimia(models.Model):
    sesion = models.CharField(max_length=150)
    nombre = models.CharField(max_length=120)
    email = models.EmailField()
    fecha = models.DateField()
    hora = models.CharField(max_length=20)
    intencion = models.TextField()
    acepta_privacidad = models.BooleanField(default=False)
    hash_sha256 = models.CharField(max_length=64, blank=True, editable=False)
    creado_en = models.DateTimeField(auto_now_add=True)

    def save(self, *args, **kwargs):
        if not self.hash_sha256:
            cadena = f"{self.sesion}|{self.nombre}|{self.email}|{self.fecha}|{self.hora}|{self.intencion}"
            # HMAC-SHA256: sin la SECRET_KEY nadie puede recalcular el sello.
            self.hash_sha256 = salted_hmac('reserva-alquimia', cadena, algorithm='sha256').hexdigest()
        super().save(*args, **kwargs)

    def __str__(self):
        return f"ALQ-{self.id} | {self.nombre} ({self.fecha})"


class MensajeContacto(models.Model):
    nombre = models.CharField(max_length=120)
    email = models.EmailField()
    asunto = models.CharField(max_length=150)
    mensaje = models.TextField(max_length=2000)
    creado_en = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-creado_en']

    def __str__(self):
        return f"{self.asunto} - {self.email}"


class Resena(models.Model):
    producto = models.ForeignKey(Producto, on_delete=models.CASCADE, related_name='resenas')
    nombre_autor = models.CharField(max_length=80)
    email_comprador = models.EmailField(blank=True, default='')
    calificacion = models.PositiveSmallIntegerField(
        validators=[MinValueValidator(1), MaxValueValidator(5)]
    )
    comentario = models.TextField(max_length=1000)
    compra_verificada = models.BooleanField(default=False)
    creado_en = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-creado_en']
        constraints = [
            models.UniqueConstraint(
                fields=['producto', 'email_comprador'],
                condition=~models.Q(email_comprador=''),
                name='una_resena_por_comprador',
            )
        ]

    def __str__(self):
        return f"{self.producto.nombre} - {self.calificacion}★ ({self.nombre_autor})"


class Pedido(models.Model):
    ESTADOS = [
        ('pendiente', 'Pendiente'),
        ('pagado', 'Pagado'),
        ('revision', 'Pagado, revisar stock'),
        ('cancelado', 'Cancelado'),
    ]
    codigo_orden = models.CharField(max_length=40, blank=True, default='', db_index=True)
    email = models.EmailField()
    nombre_cliente = models.CharField(max_length=120, blank=True, default='')
    pais = models.CharField(max_length=60, default='Chile')
    ciudad = models.CharField(max_length=80, default='Calama')
    direccion = models.CharField(max_length=200, blank=True, default='')
    moneda = models.CharField(max_length=3, default='CLP')  # CLP o COP
    subtotal = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    costo_envio = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    total = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    # Monto exacto en CLP que se le pidió cobrar a Mercado Pago.
    total_clp = models.PositiveIntegerField(default=0)
    metodo_pago = models.CharField(max_length=80, default='Mercado Pago (Modo Prueba)')
    transaccion_id = models.CharField(max_length=80, blank=True, default='')
    estado = models.CharField(max_length=20, choices=ESTADOS, default='pendiente')
    # Solo se llena si el cliente tenía la sesión iniciada al comprar.
    usuario = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True,
        on_delete=models.SET_NULL, related_name='pedidos',
    )
    creado_en = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.codigo_orden or f'Pedido #{self.id}'} - {self.email} ({self.estado})"


class DetallePedido(models.Model):
    pedido = models.ForeignKey(Pedido, on_delete=models.CASCADE, related_name='detalles')
    # PROTECT: borrar un producto no puede borrar el historial de ventas.
    producto = models.ForeignKey(Producto, on_delete=models.PROTECT)
    cantidad = models.PositiveIntegerField(default=1)
    precio_unitario = models.DecimalField(max_digits=12, decimal_places=2, default=0)

    def __str__(self):
        return f"{self.cantidad}x {self.producto.nombre} (Pedido #{self.pedido.id})"

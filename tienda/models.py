from django.db import models
from django.core.validators import MinValueValidator, MaxValueValidator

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
    
    
    precio_base_usd = models.DecimalField(max_digits=10, decimal_places=2)
    
    stock = models.PositiveIntegerField(default=0)
    imagen = models.ImageField(upload_to='productos/', blank=True, null=True)
    disponible = models.BooleanField(default=True)
    fecha_creacion = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.nombre

class Meta:
    rdering = ['-fecha_creacion']


import hashlib
from django.db import models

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
            cadena = f"{self.sesion}|{self.nombre}|{self.email}|{self.fecha}|{self.hora}"
            self.hash_sha256 = hashlib.sha256(cadena.encode('utf-8')).hexdigest()
        super().save(*args, **kwargs)

    def __str__(self):
        return f"ALQ-{self.id} | {self.nombre} ({self.fecha})"



class Resena(models.Model):
    producto = models.ForeignKey(
        Producto,
        on_delete=models.CASCADE,
        related_name='resenas'
    )
    nombre_autor = models.CharField(max_length=80)
    calificacion = models.PositiveSmallIntegerField(
        validators=[MinValueValidator(1), MaxValueValidator(5)]
    )
    comentario = models.TextField()
    compra_verificada = models.BooleanField(default=True)
    creado_en = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-creado_en']

    def __str__(self):
        return f"{self.producto.nombre} - {self.calificacion}★ ({self.nombre_autor})"



class Pedido(models.Model):
    ESTADOS = [
        ('pendiente', 'Pendiente'),
        ('pagado', 'Pagado'),
        ('cancelado', 'Cancelado'),
    ]
    codigo_orden = models.CharField(max_length=40, blank=True, default='')
    email = models.EmailField()
    nombre_cliente = models.CharField(max_length=120, blank=True, default='')
    pais = models.CharField(max_length=60, default='Chile')
    ciudad = models.CharField(max_length=80, default='Calama')
    direccion = models.CharField(max_length=200, blank=True, default='')
    moneda = models.CharField(max_length=3, default='CLP')  # CLP o COP
    subtotal = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    costo_envio = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    total = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    metodo_pago = models.CharField(max_length=80, default='Mercado Pago (Modo Prueba)')
    transaccion_id = models.CharField(max_length=80, blank=True, default='')
    estado = models.CharField(max_length=20, choices=ESTADOS, default='pagado')
    creado_en = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.codigo_orden or f'Pedido #{self.id}'} - {self.email} ({self.estado})"


class DetallePedido(models.Model):
    pedido = models.ForeignKey(Pedido, on_delete=models.CASCADE, related_name='detalles')
    producto = models.ForeignKey(Producto, on_delete=models.CASCADE)
    cantidad = models.PositiveIntegerField(default=1)
    precio_unitario = models.DecimalField(max_digits=12, decimal_places=2, default=0)

    def __str__(self):
        return f"{self.cantidad}x {self.producto.nombre} (Pedido #{self.pedido.id})"
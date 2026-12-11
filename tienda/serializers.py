from django.utils import timezone
from rest_framework import serializers

from .models import Categoria, MensajeContacto, Producto, Resena, ReservaAlquimia
from .precios import obtener_tasas, precio_en

SESIONES = ['Sesión de Alquimia & Aromaterapia', 'Armonización con Gemoterapia y Reiki']
HORAS = ['10:00', '12:00', '16:00', '18:30']


def _una_linea(texto):
    """Quita saltos de línea (evita inyección en asuntos de correo)."""
    return ' '.join(texto.split())


class CategoriaSerializer(serializers.ModelSerializer):
    class Meta:
        model = Categoria
        fields = ['id', 'nombre', 'descripcion']


class ProductoSerializer(serializers.ModelSerializer):
    categoria_nombre = serializers.ReadOnlyField(source='categoria.nombre')
    precio_clp = serializers.SerializerMethodField()
    precio_cop = serializers.SerializerMethodField()

    class Meta:
        model = Producto
        fields = [
            'id', 'nombre', 'descripcion', 'categoria', 'categoria_nombre',
            'precio_base_usd', 'precio_clp', 'precio_cop',
            'stock', 'imagen', 'disponible',
        ]

    def get_precio_clp(self, obj):
        return precio_en(obj.precio_base_usd, 'CLP', obtener_tasas())

    def get_precio_cop(self, obj):
        return precio_en(obj.precio_base_usd, 'COP', obtener_tasas())


class ResenaSerializer(serializers.ModelSerializer):
    email_comprador = serializers.EmailField(write_only=True)
    nombre_autor = serializers.CharField(min_length=2, max_length=80)
    comentario = serializers.CharField(min_length=5, max_length=1000)

    class Meta:
        model = Resena
        fields = [
            'id', 'producto', 'nombre_autor', 'email_comprador',
            'calificacion', 'comentario', 'compra_verificada', 'creado_en',
        ]
        read_only_fields = ['id', 'producto', 'compra_verificada', 'creado_en']
        validators = []  # la unicidad se comprueba en la vista


class ReservaSerializer(serializers.ModelSerializer):
    sesion = serializers.ChoiceField(choices=SESIONES)
    nombre = serializers.CharField(min_length=3, max_length=120)
    hora = serializers.ChoiceField(choices=HORAS)
    intencion = serializers.CharField(min_length=10, max_length=1000)
    acepta_privacidad = serializers.BooleanField()

    class Meta:
        model = ReservaAlquimia
        fields = ['sesion', 'nombre', 'email', 'fecha', 'hora', 'intencion', 'acepta_privacidad']

    def validate_nombre(self, valor):
        return _una_linea(valor)

    def validate_fecha(self, valor):
        if valor < timezone.localdate():
            raise serializers.ValidationError('La fecha no puede estar en el pasado.')
        return valor

    def validate_acepta_privacidad(self, valor):
        if not valor:
            raise serializers.ValidationError(
                'Debe aceptar la política de privacidad conforme a la Ley 19.628.'
            )
        return valor


class ContactoSerializer(serializers.ModelSerializer):
    mensaje = serializers.CharField(min_length=5, max_length=2000)

    class Meta:
        model = MensajeContacto
        fields = ['nombre', 'email', 'asunto', 'mensaje']

    def validate_nombre(self, valor):
        return _una_linea(valor)

    def validate_asunto(self, valor):
        return _una_linea(valor)


class ItemCarritoSerializer(serializers.Serializer):
    # Solo id y cantidad: cualquier "precio" que mande el navegador se descarta.
    id = serializers.IntegerField(min_value=1)
    cantidad = serializers.IntegerField(min_value=1, max_value=50)


class CheckoutSerializer(serializers.Serializer):
    nombre_cliente = serializers.CharField(max_length=120)
    email = serializers.EmailField()
    direccion = serializers.CharField(max_length=200)
    ciudad = serializers.CharField(max_length=80)
    pais = serializers.ChoiceField(choices=['Chile', 'Colombia'])
    tipo_entrega = serializers.ChoiceField(choices=['envio', 'retiro'])
    moneda = serializers.ChoiceField(choices=['CLP', 'COP'])
    items = serializers.ListField(child=ItemCarritoSerializer(), allow_empty=False, max_length=30)

    def validate_nombre_cliente(self, valor):
        return _una_linea(valor)

    def validate_direccion(self, valor):
        return _una_linea(valor)

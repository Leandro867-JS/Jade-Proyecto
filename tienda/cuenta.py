"""Cuentas de clientes: registro, inicio de sesión y pedidos propios."""
import hashlib

from django.contrib.auth import authenticate, get_user_model
from django.contrib.auth.password_validation import validate_password
from django.core import signing
from django.core.cache import cache
from django.core.exceptions import ValidationError as ErrorDjango
from django.db import IntegrityError
from rest_framework import serializers, status
from rest_framework.decorators import api_view, permission_classes, throttle_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from .autenticacion import crear_token
from .limites import LimiteCuenta, LimiteLoginHora, LimiteLoginMinuto, LimiteRegistro
from .models import Pedido
from .views import SAL_COMPROBANTE

User = get_user_model()

MAX_FALLOS = 5
BLOQUEO_SEGUNDOS = 15 * 60


def _error(mensaje, codigo=status.HTTP_400_BAD_REQUEST):
    return Response({'error': mensaje}, status=codigo)


def _mensajes(errores):
    """Junta los errores de un serializer en un texto sin nombres de campo."""
    if isinstance(errores, dict):
        errores = list(errores.values())
    if isinstance(errores, (list, tuple)):
        return ' '.join(_mensajes(e) for e in errores)
    return str(errores)


def _datos_usuario(usuario):
    return {'nombre': usuario.first_name, 'email': usuario.email}


def _sesion(usuario):
    return {'token': crear_token(usuario), 'usuario': _datos_usuario(usuario)}


class RegistroSerializer(serializers.Serializer):
    nombre = serializers.CharField(min_length=2, max_length=80)
    email = serializers.EmailField(max_length=150)
    password = serializers.CharField(max_length=128, trim_whitespace=False, write_only=True)

    def validate_nombre(self, valor):
        return ' '.join(valor.split())

    def validate_email(self, valor):
        valor = valor.strip().lower()
        if User.objects.filter(username__iexact=valor).exists():
            raise serializers.ValidationError('Ese correo ya tiene una cuenta. Inicia sesión.')
        return valor

    def validate(self, datos):
        candidato = User(username=datos['email'], email=datos['email'], first_name=datos['nombre'])
        try:
            validate_password(datos['password'], candidato)
        except ErrorDjango as e:
            raise serializers.ValidationError({'password': list(e.messages)})
        return datos


@api_view(['POST'])
@throttle_classes([LimiteRegistro])
def registro(request):
    serializer = RegistroSerializer(data=request.data)
    if not serializer.is_valid():
        return _error(_mensajes(serializer.errors))
    datos = serializer.validated_data
    try:
        usuario = User.objects.create_user(
            username=datos['email'], email=datos['email'],
            password=datos['password'], first_name=datos['nombre'],
        )
    except IntegrityError:  # dos registros a la vez con el mismo correo
        return _error('Ese correo ya tiene una cuenta. Inicia sesión.')
    return Response(_sesion(usuario), status=status.HTTP_201_CREATED)


def _clave_fallos(email):
    return 'login-fallos:' + hashlib.sha256(email.encode()).hexdigest()


@api_view(['POST'])
@throttle_classes([LimiteLoginMinuto, LimiteLoginHora])
def login(request):
    email = str(request.data.get('email') or '').strip().lower()[:150]
    password = str(request.data.get('password') or '')[:128]
    clave = _clave_fallos(email)

    # Además del límite por IP, una cuenta se bloquea tras varios fallos (frena ataques repartidos).
    if cache.get(clave, 0) >= MAX_FALLOS:
        return _error('Demasiados intentos con esta cuenta. Prueba de nuevo en 15 minutos.',
                      status.HTTP_429_TOO_MANY_REQUESTS)

    usuario = authenticate(request=None, username=email, password=password)
    if usuario is None:
        cache.set(clave, cache.get(clave, 0) + 1, BLOQUEO_SEGUNDOS)
        # Mismo mensaje exista o no el correo.
        return _error('Correo o contraseña incorrectos.')

    cache.delete(clave)
    return Response(_sesion(usuario))


@api_view(['GET'])
@permission_classes([IsAuthenticated])
@throttle_classes([LimiteCuenta])
def yo(request):
    return Response(_datos_usuario(request.user))


@api_view(['GET'])
@permission_classes([IsAuthenticated])
@throttle_classes([LimiteCuenta])
def mis_pedidos(request):
    """Solo pedidos hechos con la sesión iniciada: el correo del checkout no está verificado."""
    pedidos = (
        Pedido.objects
        .filter(usuario=request.user, estado__in=['pagado', 'revision'])
        .prefetch_related('detalles__producto')
        .order_by('-creado_en')[:50]
    )
    return Response([{
        'codigo_orden': p.codigo_orden,
        'creado_en': p.creado_en,
        'estado': p.estado,
        'moneda': p.moneda,
        'total': float(p.total),
        'productos': [{'nombre': d.producto.nombre, 'cantidad': d.cantidad} for d in p.detalles.all()],
        'comprobante_url': f"/api/pedidos/{p.id}/comprobante/?token={signing.dumps(p.pk, salt=SAL_COMPROBANTE)}",
    } for p in pedidos])

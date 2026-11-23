from rest_framework import viewsets
from .models import Producto, Categoria
from .serializers import ProductoSerializer, CategoriaSerializer
from .models import Producto,Resena, DetallePedido

class CategoriaViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = Categoria.objects.all().order_by('nombre')
    serializer_class = CategoriaSerializer

class ProductoViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class = ProductoSerializer

    def get_queryset(self):
        queryset = (
            Producto.objects
            .filter(disponible=True)
            .select_related('categoria')
            .order_by('-fecha_creacion')
        )
        categoria = self.request.query_params.get('categoria')
        if categoria:
            queryset = queryset.filter(categoria__nombre__iexact=categoria)
        return queryset

from django.core.mail import send_mail
from django.conf import settings
from rest_framework.decorators import api_view
from rest_framework.response import Response
from rest_framework import status
from .models import ReservaAlquimia

@api_view(['POST'])
def crear_reserva_alquimia(request):
    data = request.data

    if not data.get('acepta_privacidad'):
        return Response(
            {'error': 'Debe aceptar la política de privacidad conforme a la Ley 19.628.'},
            status=status.HTTP_400_BAD_REQUEST
        )

    reserva = ReservaAlquimia.objects.create(
        sesion=data.get('sesion', 'Sesión de Alquimia'),
        nombre=data.get('nombre', ''),
        email=data.get('email', ''),
        fecha=data.get('fecha'),
        hora=data.get('hora', ''),
        intencion=data.get('intencion', ''),
        acepta_privacidad=True
    )

    asunto = f"Nueva Solicitud Alquimia - {reserva.nombre} ({reserva.fecha})"
    cuerpo = (
        f"Nueva solicitud de Alquimia recibida:\n\n"
        f"Cliente: {reserva.nombre}\n"
        f"Correo: {reserva.email}\n"
        f"Sesión: {reserva.sesion}\n"
        f"Fecha y Hora: {reserva.fecha} - {reserva.hora} hrs\n"
        f"Intención: {reserva.intencion}\n"
        f"Firma SHA-256: {reserva.hash_sha256}\n"
        f"Consentimiento Ley 19.628: Aceptado\n"
    )

    send_mail(
        asunto,
        cuerpo,
        getattr(settings, 'DEFAULT_FROM_EMAIL', 'notificaciones@jadearomas.cl'),
        ['administracion@jadearomas.cl'],
        fail_silently=True,
    )

    return Response({
        'id': f"ALQ-{reserva.id}",
        'hash_sha256': reserva.hash_sha256,
        'mensaje': 'Solicitud registrada y notificada con éxito.'
    }, status=status.HTTP_201_CREATED)


from django.shortcuts import get_object_or_404
from .models import Producto, Resena
from .serializers import ResenaSerializer


@api_view(['GET', 'POST'])
def resenas_producto(request, producto_id):
    producto = get_object_or_404(Producto, pk=producto_id)

    if request.method == 'GET':
        resenas = Resena.objects.filter(producto=producto)
        serializer = ResenaSerializer(resenas, many=True)
        return Response(serializer.data)

    email = (request.data.get('email_comprador') or '').strip().lower()
    if not email:
        return Response(
            {'error': 'Debes ingresar el correo electrónico utilizado en tu compra.'},
            status=status.HTTP_400_BAD_REQUEST
        )

    # Candado 1: Verificar que exista un pedido pagado de este producto con ese correo
    compro_producto = DetallePedido.objects.filter(
        pedido__email__iexact=email,
        pedido__estado='pagado',
        producto=producto
    ).exists()

    if not compro_producto:
        return Response(
            {'error': 'Solo los clientes que han comprado este producto pueden dejar una reseña.'},
            status=status.HTTP_403_FORBIDDEN
        )

    # Candado 2: Evitar que el mismo comprador publique múltiples reseñas del mismo producto
    ya_reseno = Resena.objects.filter(
        producto=producto,
        email_comprador__iexact=email
    ).exists()

    if ya_reseno:
        return Response(
            {'error': 'Ya publicaste una reseña para este producto.'},
            status=status.HTTP_400_BAD_REQUEST
        )

    serializer = ResenaSerializer(data=request.data)
    if serializer.is_valid():
        serializer.save(producto=producto, email_comprador=email, compra_verificada=True)
        return Response(serializer.data, status=status.HTTP_201_CREATED)

    return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
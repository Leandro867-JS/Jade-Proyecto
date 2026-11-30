import time
import uuid
from decimal import Decimal

from django.conf import settings
from django.core.mail import EmailMessage, send_mail
from django.db import transaction
from django.http import HttpResponse
from django.shortcuts import get_object_or_404
import mercadopago
import requests
from rest_framework import status, viewsets
from rest_framework.decorators import api_view
from rest_framework.response import Response

from .models import (
    Categoria,
    DetallePedido,
    Pedido,
    Producto,
    Resena,
    ReservaAlquimia,
)
from .pdf_utils import formatear_monto, generar_comprobante_pdf
from .serializers import CategoriaSerializer, ProductoSerializer, ResenaSerializer


# ==========================================
# 1. VIEWSETS (CATÁLOGO Y PRODUCTOS)
# ==========================================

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


# ==========================================
# 2. RESERVAS DE ALQUIMIA
# ==========================================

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


# ==========================================
# 3. RESEÑAS VERIFICADAS
# ==========================================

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


# ==========================================
# 4. TARIFAS DE ENVÍO Y CONVERSIÓN DE DIVISAS
# ==========================================

TARIFAS_ENVIO = {
    'retiro': {'pais': 'Chile', 'ciudad': 'Retiro en tienda (Calama)', 'moneda': 'CLP', 'costo': 0, 'dias': 'Coordinar retiro'},
    'calama': {'pais': 'Chile', 'ciudad': 'Calama', 'moneda': 'CLP', 'costo': 2000, 'dias': 'Se envía al día siguiente'},
    'santiago': {'pais': 'Chile', 'ciudad': 'Santiago', 'moneda': 'CLP', 'costo': 5000, 'dias': 'Se envía al día siguiente'},
    'standard': {'pais': 'Chile', 'ciudad': 'Standard (Otras regiones)', 'moneda': 'CLP', 'costo': 12000, 'dias': '2-5 días hábiles'},
    'bogota': {'pais': 'Colombia', 'ciudad': 'Bogotá', 'moneda': 'COP', 'costo': 18000, 'dias': '2-3 días hábiles'},
    'bogotá': {'pais': 'Colombia', 'ciudad': 'Bogotá', 'moneda': 'COP', 'costo': 18000, 'dias': '2-3 días hábiles'},
    'medellin': {'pais': 'Colombia', 'ciudad': 'Medellín', 'moneda': 'COP', 'costo': 22000, 'dias': '3-5 días hábiles'},
    'medellín': {'pais': 'Colombia', 'ciudad': 'Medellín', 'moneda': 'COP', 'costo': 22000, 'dias': '3-5 días hábiles'},
}

# Caché en memoria para optimizar peticiones a open.er-api.com
_CACHE_API_CLP = {
    'timestamp': 0,
    'rates': {'CLP': 1.0, 'USD': 0.00105263, 'COP': 3.39073}
}


def obtener_tasas_er_api():
    ahora = time.time()
    if ahora - _CACHE_API_CLP['timestamp'] < 3600:
        return _CACHE_API_CLP['rates']

    try:
        resp = requests.get('https://open.er-api.com/v6/latest/CLP', timeout=3)
        if resp.status_code == 200:
            datos = resp.json().get('rates', {})
            _CACHE_API_CLP['rates'] = {
                'CLP': 1.0,
                'USD': float(datos.get('USD', 0.00105263)),
                'COP': float(datos.get('COP', 3.39073)),
            }
            _CACHE_API_CLP['timestamp'] = ahora
            return _CACHE_API_CLP['rates']
    except Exception as e:
        print(f"[ALERTA API ER] Falló open.er-api.com: {e}")

    return _CACHE_API_CLP['rates']


def calcular_tarifa_envio(ciudad, pais='Chile', tipo_entrega='envio'):
    if (tipo_entrega or '').strip().lower() == 'retiro':
        return TARIFAS_ENVIO['retiro']

    clave = (ciudad or '').strip().lower()
    if clave in TARIFAS_ENVIO:
        return TARIFAS_ENVIO[clave]

    pais_norm = (pais or '').strip().lower()
    if 'colombia' in pais_norm:
        return {'pais': 'Colombia', 'ciudad': ciudad or 'Otras ciudades CO', 'moneda': 'COP', 'costo': 25000, 'dias': '3-6 días hábiles'}
    return {'pais': 'Chile', 'ciudad': ciudad or 'Standard', 'moneda': 'CLP', 'costo': 12000, 'dias': '2-5 días hábiles'}


def obtener_precio_producto(producto, moneda, item_data=None):
    # 1. Obtener el valor base guardado (sea USD 10 o CLP)
    val = getattr(producto, 'precio', None)
    if val is None or float(val) <= 0:
        val = getattr(producto, 'precio_clp', None) or (item_data.get('precio') if item_data else None) or 10

    try:
        valor_num = float(val)
    except (ValueError, TypeError):
        valor_num = 10.0

    tasas = obtener_tasas_er_api()
    rate_usd = tasas.get('USD', 0.00105263)
    rate_cop = tasas.get('COP', 3.39073)

    # Si el valor guardado es <= 100, corresponde al valor base en USD (ej: 10)
    if valor_num <= 100:
        precio_clp = round(valor_num / rate_usd)
    else:
        precio_clp = round(valor_num)

    # Conversión a pesos colombianos
    if moneda == 'COP':
        precio_cop_fijo = getattr(producto, 'precio_cop', None)
        if precio_cop_fijo and float(precio_cop_fijo) > 0:
            return Decimal(str(int(round(float(precio_cop_fijo)))))
        precio_cop = round(precio_clp * rate_cop)
        return Decimal(str(int(precio_cop)))

    return Decimal(str(int(precio_clp)))


@api_view(['GET'])
def cotizar_envio(request):
    ciudad = request.query_params.get('ciudad', 'Calama')
    pais = request.query_params.get('pais', 'Chile')
    tipo_entrega = request.query_params.get('tipo_entrega', 'envio')
    tarifa = calcular_tarifa_envio(ciudad, pais, tipo_entrega)
    return Response(tarifa)


# ==========================================
# 5. INTEGRACIÓN MERCADO PAGO Y COMPROBANTES
# ==========================================

@api_view(['POST'])
def crear_preferencia_mp(request):
    data = request.data
    items = data.get('items', [])
    email = (data.get('email') or '').strip().lower()
    nombre = (data.get('nombre_cliente') or '').strip()
    ciudad = (data.get('ciudad') or 'Calama').strip()
    pais = (data.get('pais') or 'Chile').strip()
    direccion = (data.get('direccion') or '').strip()
    tipo_entrega = (data.get('tipo_entrega') or 'envio').strip().lower()

    if not email or not nombre:
        return Response({'error': 'Nombre y correo son obligatorios.'}, status=status.HTTP_400_BAD_REQUEST)
    if not items:
        return Response({'error': 'El carrito está vacío.'}, status=status.HTTP_400_BAD_REQUEST)

    tarifa = calcular_tarifa_envio(ciudad, pais, tipo_entrega)
    moneda_pedido = data.get('moneda') or tarifa['moneda']

    tasas = obtener_tasas_er_api()
    rate_cop = Decimal(str(tasas.get('COP', 3.39073)))

    if tarifa['moneda'] == moneda_pedido:
        costo_envio = Decimal(str(tarifa['costo']))
    elif moneda_pedido == 'COP':
        costo_envio = Decimal(str(round(Decimal(str(tarifa['costo'])) * rate_cop)))
    else:
        costo_envio = Decimal(str(round(Decimal(str(tarifa['costo'])) / rate_cop)))

    try:
        with transaction.atomic():
            subtotal = Decimal('0')
            detalles_preparados = []
            mp_items = []

            for item in items:
                prod_id = item.get('id')
                cantidad = int(item.get('cantidad', 1))
                if cantidad <= 0:
                    raise ValueError('La cantidad debe ser mayor a cero.')

                producto = Producto.objects.get(pk=prod_id)
                if producto.stock < cantidad:
                    raise ValueError(f'Stock insuficiente para {producto.nombre} (disponibles: {producto.stock}).')

                precio_u = obtener_precio_producto(producto, moneda_pedido, item)
                subtotal += precio_u * cantidad
                detalles_preparados.append((producto, cantidad, precio_u))

                # Mercado Pago Chile liquida los ítems en CLP
                precio_clp = int(round(float(obtener_precio_producto(producto, 'CLP', item))))
                mp_items.append({
                    'id': str(producto.id),
                    'title': producto.nombre,
                    'quantity': cantidad,
                    'unit_price': precio_clp,
                    'currency_id': 'CLP',
                })

            envio_clp = int(round(float(costo_envio) / float(rate_cop))) if moneda_pedido == 'COP' else int(round(float(costo_envio)))
            if envio_clp > 0:
                mp_items.append({
                    'id': 'ENVIO',
                    'title': f"Envío ({tarifa['ciudad']})",
                    'quantity': 1,
                    'unit_price': envio_clp,
                    'currency_id': 'CLP',
                })

            codigo_orden = f"JADE-{uuid.uuid4().hex[:8].upper()}"
            total = subtotal + costo_envio

            pedido = Pedido.objects.create(
                codigo_orden=codigo_orden,
                email=email,
                nombre_cliente=nombre,
                pais=tarifa['pais'],
                ciudad=tarifa['ciudad'],
                direccion=direccion,
                moneda=moneda_pedido,
                subtotal=subtotal,
                costo_envio=costo_envio,
                total=total,
                metodo_pago='Mercado Pago (Modo Prueba)',
                estado='pendiente',
            )

            for producto, cantidad, precio_u in detalles_preparados:
                DetallePedido.objects.create(
                    pedido=pedido,
                    producto=producto,
                    cantidad=cantidad,
                    precio_unitario=precio_u,
                )
    except Producto.DoesNotExist:
        return Response({'error': 'Uno de los productos del carrito ya no existe.'}, status=status.HTTP_404_NOT_FOUND)
    except ValueError as e:
        return Response({'error': str(e)}, status=status.HTTP_400_BAD_REQUEST)

    sdk = mercadopago.SDK(settings.MERCADOPAGO_ACCESS_TOKEN)
    frontend_url = settings.FRONTEND_URL.rstrip('/')

    preference_data = {
        'items': mp_items,
        'external_reference': pedido.codigo_orden,
        'back_urls': {
            'success': f'{frontend_url}/gracias',
            'failure': f'{frontend_url}/checkout?pago=rechazado',
            'pending': f'{frontend_url}/gracias',
        },
    }

    if frontend_url.startswith('https://'):
        preference_data['auto_return'] = 'approved'

    result = sdk.preference().create(preference_data)
    mp_response = result.get('response', {})

    if result.get('status') not in (200, 201) or not mp_response.get('init_point'):
        return Response(
            {
                'error': 'Mercado Pago rechazó la creación de la preferencia.',
                'detalle': mp_response,
            },
            status=status.HTTP_502_BAD_GATEWAY
        )

    return Response({
        'pedido_id': pedido.id,
        'codigo_orden': pedido.codigo_orden,
        'preference_id': mp_response['id'],
        'init_point': mp_response['init_point'],
    }, status=status.HTTP_201_CREATED)


@api_view(['POST'])
def confirmar_pago_mp(request):
    payment_id = request.data.get('payment_id')
    external_reference = request.data.get('external_reference')

    if not payment_id:
        return Response({'error': 'Falta el payment_id de Mercado Pago.'}, status=status.HTTP_400_BAD_REQUEST)

    sdk = mercadopago.SDK(settings.MERCADOPAGO_ACCESS_TOKEN)
    payment_info = sdk.payment().get(payment_id)

    if payment_info.get('status') != 200:
        return Response({'error': 'No se pudo verificar el pago en Mercado Pago.'}, status=status.HTTP_400_BAD_REQUEST)

    pago = payment_info['response']
    estado_mp = pago.get('status')
    ref_mp = pago.get('external_reference') or external_reference

    if estado_mp != 'approved':
        return Response(
            {'error': f'El pago aún no está aprobado (estado actual: {estado_mp}).', 'estado_mp': estado_mp},
            status=status.HTTP_400_BAD_REQUEST
        )

    enviar_correos = False

    try:
        with transaction.atomic():
            pedido = Pedido.objects.select_for_update().get(codigo_orden=ref_mp)

            if pedido.estado != 'pagado':
                for det in pedido.detalles.select_related('producto').all():
                    prod = Producto.objects.select_for_update().get(pk=det.producto_id)
                    if prod.stock < det.cantidad:
                        raise ValueError(f'Stock insuficiente al confirmar {prod.nombre}.')
                    prod.stock -= det.cantidad
                    prod.save(update_fields=['stock'])

                pedido.estado = 'pagado'
                pedido.transaccion_id = f"MP-{payment_id}"
                pedido.save(update_fields=['estado', 'transaccion_id'])
                enviar_correos = True
    except Pedido.DoesNotExist:
        return Response({'error': 'Pedido no encontrado para esta transacción.'}, status=status.HTTP_404_NOT_FOUND)
    except ValueError as e:
        return Response({'error': str(e)}, status=status.HTTP_400_BAD_REQUEST)

    if enviar_correos:
        pdf_bytes = generar_comprobante_pdf(pedido)
        nombre_pdf = f"comprobante_{pedido.codigo_orden}.pdf"
        remitente = getattr(settings, 'DEFAULT_FROM_EMAIL', 'notificaciones@jadearomas.cl')

        asunto = f"Confirmación de compra {pedido.codigo_orden} - Jade Aromas"
        cuerpo = (
            f"¡Gracias por tu compra, {pedido.nombre_cliente}!\n\n"
            f"Orden: {pedido.codigo_orden}\n"
            f"ID Pago Mercado Pago: {pedido.transaccion_id}\n"
            f"Envío a: {pedido.ciudad}, {pedido.pais}\n"
            f"Total pagado: {formatear_monto(pedido.total, pedido.moneda)}\n\n"
            f"Adjuntamos tu comprobante de compra en formato PDF."
        )

        try:
            correo = EmailMessage(
                subject=asunto,
                body=cuerpo,
                from_email=remitente,
                to=[pedido.email, 'administracion@jadearomas.cl'],
            )
            correo.attach(nombre_pdf, pdf_bytes, 'application/pdf')
            correo.send(fail_silently=True)
        except Exception as e:
            print(f"Alerta envío comprobante: {e}")

    return Response({
        'pedido_id': pedido.id,
        'codigo_orden': pedido.codigo_orden,
        'transaccion_id': pedido.transaccion_id,
        'estado': pedido.estado,
        'nombre_cliente': pedido.nombre_cliente,
        'email': pedido.email,
        'ciudad': pedido.ciudad,
        'pais': pedido.pais,
        'moneda': pedido.moneda,
        'subtotal': float(pedido.subtotal),
        'costo_envio': float(pedido.costo_envio),
        'total': float(pedido.total),
        'comprobante_url': f"/api/pedidos/{pedido.id}/comprobante/",
    }, status=status.HTTP_200_OK)


@api_view(['GET'])
def descargar_comprobante_pdf(request, pedido_id):
    pedido = get_object_or_404(Pedido, pk=pedido_id)
    pdf_bytes = generar_comprobante_pdf(pedido)
    response = HttpResponse(pdf_bytes, content_type='application/pdf')
    response['Content-Disposition'] = f'attachment; filename="comprobante_{pedido.codigo_orden}.pdf"'
    return response
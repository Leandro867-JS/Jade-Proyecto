import logging
import unicodedata
import uuid
from decimal import Decimal

import mercadopago
from django.conf import settings
from django.core import signing
from django.core.mail import EmailMessage
from django.db import IntegrityError, transaction
from django.db.models import F
from django.http import Http404, HttpResponse
from django.shortcuts import get_object_or_404
from rest_framework import status, viewsets
from rest_framework.decorators import api_view, throttle_classes
from rest_framework.response import Response

from .limites import (
    LimiteBusqueda,
    LimiteConfirmar,
    LimiteContacto,
    LimiteEnvios,
    LimitePagos,
    LimiteResenas,
    LimiteReservas,
)
from .models import Categoria, DetallePedido, Pedido, Producto, Resena
from .pdf_utils import formatear_monto, generar_comprobante_pdf
from .precios import calcular_tarifa_envio, convertir, obtener_tasas, precio_en
from .serializers import (
    CategoriaSerializer,
    CheckoutSerializer,
    ContactoSerializer,
    ProductoSerializer,
    ResenaSerializer,
    ReservaSerializer,
)

log = logging.getLogger(__name__)

SAL_COMPROBANTE = 'comprobante-pedido'
VIGENCIA_COMPROBANTE = 60 * 60 * 24 * 7  # 7 días


def _error(mensaje, codigo=status.HTTP_400_BAD_REQUEST):
    return Response({'error': mensaje}, status=codigo)


def _primer_error(errores):
    """Convierte los errores de un serializer en un solo texto para el frontend."""
    if isinstance(errores, dict):
        campo, detalle = next(iter(errores.items()))
        return f'{campo}: {_primer_error(detalle)}'
    if isinstance(errores, list):
        return _primer_error(next(e for e in errores if e))
    return str(errores)


def _enviar_correo(asunto, cuerpo, destinatarios, adjunto=None, responder_a=None):
    """Un fallo de correo se registra, pero no rompe la compra ni la reserva."""
    try:
        correo = EmailMessage(
            subject=asunto,
            body=cuerpo,
            from_email=settings.DEFAULT_FROM_EMAIL,
            to=destinatarios,
            reply_to=[responder_a] if responder_a else None,
        )
        if adjunto:
            correo.attach(*adjunto)
        correo.send()
    except Exception:
        log.exception('No se pudo enviar el correo "%s"', asunto)


# ==========================================
# 1. CATÁLOGO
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


@api_view(['GET'])
def tasas_cambio(request):
    return Response(obtener_tasas())


def _normalizar(texto):
    """Minúsculas y sin tildes: "Sueña" y "suena" se encuentran entre sí."""
    base = unicodedata.normalize('NFD', texto.lower())
    return ''.join(c for c in base if unicodedata.category(c) != 'Mn')


@api_view(['GET'])
@throttle_classes([LimiteBusqueda])
def buscar_productos(request):
    terminos = _normalizar(request.query_params.get('q', '')[:60]).split()[:6]
    if not terminos:
        return Response([])
    try:
        limite = min(max(int(request.query_params.get('limite', 24)), 1), 48)
    except ValueError:
        limite = 24

    # El catálogo es pequeño: se filtra en Python porque SQLite no ignora tildes.
    encontrados = []
    for producto in Producto.objects.filter(disponible=True).select_related('categoria'):
        nombre = _normalizar(producto.nombre)
        texto = f"{nombre} {_normalizar(producto.descripcion)} {_normalizar(producto.categoria.nombre)}"
        if all(t in texto for t in terminos):
            encontrados.append((sum(t in nombre for t in terminos), producto))
    encontrados.sort(key=lambda par: -par[0])  # primero los que coinciden en el nombre

    productos = [p for _, p in encontrados[:limite]]
    return Response(ProductoSerializer(productos, many=True, context={'request': request}).data)


# ==========================================
# 2. RESERVAS Y CONTACTO
# ==========================================

@api_view(['POST'])
@throttle_classes([LimiteReservas])
def crear_reserva_alquimia(request):
    serializer = ReservaSerializer(data=request.data)
    if not serializer.is_valid():
        return _error(_primer_error(serializer.errors))
    reserva = serializer.save()

    _enviar_correo(
        f"Nueva Solicitud Alquimia - {reserva.nombre} ({reserva.fecha})",
        (
            f"Nueva solicitud de Alquimia recibida:\n\n"
            f"Cliente: {reserva.nombre}\n"
            f"Correo: {reserva.email}\n"
            f"Sesión: {reserva.sesion}\n"
            f"Fecha y Hora: {reserva.fecha} - {reserva.hora} hrs\n"
            f"Intención: {reserva.intencion}\n"
            f"Sello HMAC-SHA256: {reserva.hash_sha256}\n"
            f"Consentimiento Ley 19.628: Aceptado\n"
        ),
        [settings.CORREO_ADMIN],
        responder_a=reserva.email,
    )

    return Response({
        'id': f"ALQ-{reserva.id}",
        'hash_sha256': reserva.hash_sha256,
        'mensaje': 'Solicitud registrada.'
    }, status=status.HTTP_201_CREATED)


@api_view(['POST'])
@throttle_classes([LimiteContacto])
def crear_mensaje_contacto(request):
    serializer = ContactoSerializer(data=request.data)
    if not serializer.is_valid():
        return _error(_primer_error(serializer.errors))
    mensaje = serializer.save()
    _enviar_correo(
        f"Contacto web: {mensaje.asunto}",
        f"De: {mensaje.nombre} <{mensaje.email}>\n\n{mensaje.mensaje}",
        [settings.CORREO_ADMIN],
        responder_a=mensaje.email,
    )
    return Response({'mensaje': 'Mensaje recibido.'}, status=status.HTTP_201_CREATED)


# ==========================================
# 3. RESEÑAS VERIFICADAS
# ==========================================

@api_view(['GET', 'POST'])
@throttle_classes([LimiteResenas])
def resenas_producto(request, producto_id):
    producto = get_object_or_404(Producto, pk=producto_id, disponible=True)

    if request.method == 'GET':
        resenas = Resena.objects.filter(producto=producto)
        return Response(ResenaSerializer(resenas, many=True).data)

    serializer = ResenaSerializer(data=request.data)
    if not serializer.is_valid():
        return _error(_primer_error(serializer.errors))

    email = serializer.validated_data['email_comprador'].lower()
    codigo = str(request.data.get('codigo_orden') or '').strip().upper()

    # Se exige correo Y código de orden: saber el correo de alguien no basta.
    compro = bool(codigo) and DetallePedido.objects.filter(
        pedido__codigo_orden=codigo,
        pedido__email__iexact=email,
        pedido__estado='pagado',
        producto=producto,
    ).exists()
    if not compro:
        return _error('No pudimos verificar la compra con ese correo y código de orden.',
                      status.HTTP_403_FORBIDDEN)

    if Resena.objects.filter(producto=producto, email_comprador__iexact=email).exists():
        return _error('Ya publicaste una reseña para este producto.')

    try:
        with transaction.atomic():
            serializer.save(producto=producto, email_comprador=email, compra_verificada=True)
    except IntegrityError:
        return _error('Ya publicaste una reseña para este producto.')

    return Response(serializer.data, status=status.HTTP_201_CREATED)


# ==========================================
# 4. ENVÍOS
# ==========================================

@api_view(['GET'])
@throttle_classes([LimiteEnvios])
def cotizar_envio(request):
    return Response(calcular_tarifa_envio(
        request.query_params.get('ciudad', 'calama'),
        request.query_params.get('pais', 'Chile'),
        request.query_params.get('tipo_entrega', 'envio'),
    ))


# ==========================================
# 5. MERCADO PAGO Y COMPROBANTES
# ==========================================

@api_view(['POST'])
@throttle_classes([LimitePagos])
def crear_preferencia_mp(request):
    serializer = CheckoutSerializer(data=request.data)
    if not serializer.is_valid():
        return _error(_primer_error(serializer.errors))
    datos = serializer.validated_data

    if not settings.MERCADOPAGO_ACCESS_TOKEN:
        log.error('Falta MERCADOPAGO_ACCESS_TOKEN')
        return _error('El pago no está disponible en este momento.', status.HTTP_503_SERVICE_UNAVAILABLE)

    # Se suman las líneas repetidas para que no puedan saltarse el control de stock.
    cantidades = {}
    for item in datos['items']:
        cantidades[item['id']] = cantidades.get(item['id'], 0) + item['cantidad']

    productos = Producto.objects.filter(disponible=True).in_bulk(list(cantidades))
    if len(productos) != len(cantidades):
        return _error('Uno de los productos del carrito ya no está disponible.', status.HTTP_404_NOT_FOUND)

    tasas = obtener_tasas()
    moneda = datos['moneda']
    tarifa = calcular_tarifa_envio(datos['ciudad'], datos['pais'], datos['tipo_entrega'])
    costo_envio = convertir(tarifa['costo'], tarifa['moneda'], moneda, tasas)
    envio_clp = convertir(tarifa['costo'], tarifa['moneda'], 'CLP', tasas)

    subtotal = 0
    total_clp = envio_clp
    detalles = []
    mp_items = []

    for prod_id, cantidad in cantidades.items():
        producto = productos[prod_id]
        if producto.stock < cantidad:
            return _error(f'Stock insuficiente para {producto.nombre} (disponibles: {producto.stock}).')

        precio = precio_en(producto.precio_base_usd, moneda, tasas)
        precio_clp = precio_en(producto.precio_base_usd, 'CLP', tasas)
        subtotal += precio * cantidad
        total_clp += precio_clp * cantidad
        detalles.append((producto, cantidad, precio))
        # Mercado Pago Chile cobra en CLP
        mp_items.append({
            'id': str(producto.id),
            'title': producto.nombre,
            'quantity': cantidad,
            'unit_price': precio_clp,
            'currency_id': 'CLP',
        })

    if envio_clp > 0:
        mp_items.append({
            'id': 'ENVIO',
            'title': f"Envío ({tarifa['ciudad']})",
            'quantity': 1,
            'unit_price': envio_clp,
            'currency_id': 'CLP',
        })

    with transaction.atomic():
        pedido = Pedido.objects.create(
            codigo_orden=f"JADE-{uuid.uuid4().hex[:16].upper()}",
            email=datos['email'].lower(),
            nombre_cliente=datos['nombre_cliente'],
            pais=tarifa['pais'],
            ciudad=tarifa['ciudad'],
            direccion=datos['direccion'],
            moneda=moneda,
            subtotal=subtotal,
            costo_envio=costo_envio,
            total=subtotal + costo_envio,
            total_clp=total_clp,
            estado='pendiente',
            usuario=request.user if request.user.is_authenticated else None,
        )
        DetallePedido.objects.bulk_create([
            DetallePedido(pedido=pedido, producto=p, cantidad=c, precio_unitario=u)
            for p, c, u in detalles
        ])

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

    try:
        result = mercadopago.SDK(settings.MERCADOPAGO_ACCESS_TOKEN).preference().create(preference_data)
    except Exception:
        log.exception('Error al llamar a Mercado Pago')
        result = {}

    respuesta = result.get('response') or {}
    if result.get('status') not in (200, 201) or not respuesta.get('init_point'):
        # El detalle queda en el log del servidor, no se envía al navegador.
        log.error('Mercado Pago rechazó la preferencia: %s', respuesta)
        pedido.estado = 'cancelado'
        pedido.save(update_fields=['estado'])
        return _error('No pudimos iniciar el pago con Mercado Pago.', status.HTTP_502_BAD_GATEWAY)

    return Response({
        'pedido_id': pedido.id,
        'codigo_orden': pedido.codigo_orden,
        'preference_id': respuesta['id'],
        'init_point': respuesta['init_point'],
    }, status=status.HTTP_201_CREATED)


class _SinStock(Exception):
    pass


def _registrar_pago(pedido, transaccion):
    """
    Marca el pedido como pagado una sola vez y descuenta stock.
    Usa UPDATE condicionales porque SQLite ignora select_for_update().
    Devuelve True solo para la petición que procesó el pago.
    """
    with transaction.atomic():
        tomado = Pedido.objects.filter(pk=pedido.pk, estado='pendiente').update(
            estado='pagado', transaccion_id=transaccion
        )
        if not tomado:
            return False
        try:
            with transaction.atomic():
                for det in pedido.detalles.all():
                    descontado = Producto.objects.filter(
                        pk=det.producto_id, stock__gte=det.cantidad
                    ).update(stock=F('stock') - det.cantidad)
                    if not descontado:
                        raise _SinStock
        except _SinStock:
            # El dinero ya se cobró: queda registrado para que el admin lo resuelva.
            Pedido.objects.filter(pk=pedido.pk).update(estado='revision')
    return True


@api_view(['POST'])
@throttle_classes([LimiteConfirmar])
def confirmar_pago_mp(request):
    payment_id = str(request.data.get('payment_id') or '')
    referencia = str(request.data.get('external_reference') or '')
    invalido = 'No se pudo verificar el pago en Mercado Pago.'

    if not (payment_id.isascii() and payment_id.isdigit() and len(payment_id) <= 20) or not referencia:
        return _error(invalido)

    try:
        info = mercadopago.SDK(settings.MERCADOPAGO_ACCESS_TOKEN).payment().get(payment_id)
    except Exception:
        log.exception('Error al consultar el pago %s', payment_id)
        return _error(invalido, status.HTTP_502_BAD_GATEWAY)

    if info.get('status') != 200:
        return _error(invalido)

    pago = info['response']
    if pago.get('status') != 'approved':
        return _error('El pago aún no está aprobado.')

    # La referencia la dice Mercado Pago; la del navegador solo debe coincidir.
    if pago.get('external_reference') != referencia:
        return _error(invalido)

    pedido = Pedido.objects.filter(codigo_orden=referencia).first()
    if not pedido:
        return _error(invalido, status.HTTP_404_NOT_FOUND)

    monto = Decimal(str(pago.get('transaction_amount') or 0))
    if pago.get('currency_id') != 'CLP' or pedido.total_clp <= 0 or monto != pedido.total_clp:
        log.error('Monto no coincide en %s: pagado %s, esperado %s', referencia, monto, pedido.total_clp)
        return _error('El monto pagado no coincide con el pedido. Contáctanos.')

    transaccion = f"MP-{payment_id}"
    recien_pagado = _registrar_pago(pedido, transaccion)
    pedido.refresh_from_db()

    if pedido.estado not in ('pagado', 'revision') or pedido.transaccion_id != transaccion:
        log.error('Pago %s aprobado para pedido %s en estado %s (revisar devolución)',
                  payment_id, referencia, pedido.estado)
        return _error('Este pedido no puede registrar ese pago. Contáctanos.')

    if recien_pagado:
        aviso = ''
        if pedido.estado == 'revision':
            aviso = '\nEstamos revisando el stock de tu pedido y te contactaremos.\n'
        _enviar_correo(
            f"Confirmación de compra {pedido.codigo_orden} - Jade Aromas",
            (
                f"¡Gracias por tu compra, {pedido.nombre_cliente}!\n\n"
                f"Orden: {pedido.codigo_orden}\n"
                f"ID Pago Mercado Pago: {pedido.transaccion_id}\n"
                f"Envío a: {pedido.ciudad}, {pedido.pais}\n"
                f"Total pagado: {formatear_monto(pedido.total, pedido.moneda)}\n{aviso}\n"
                f"Adjuntamos tu comprobante de compra en formato PDF."
            ),
            [pedido.email, settings.CORREO_ADMIN],
            adjunto=(f"comprobante_{pedido.codigo_orden}.pdf",
                     generar_comprobante_pdf(pedido), 'application/pdf'),
        )

    token = signing.dumps(pedido.pk, salt=SAL_COMPROBANTE)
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
        'comprobante_url': f"/api/pedidos/{pedido.id}/comprobante/?token={token}",
    })


@api_view(['GET'])
def descargar_comprobante_pdf(request, pedido_id):
    # Sin un token firmado por el servidor no se puede ver ningún comprobante.
    try:
        firmado = signing.loads(request.query_params.get('token', ''),
                                salt=SAL_COMPROBANTE, max_age=VIGENCIA_COMPROBANTE)
    except signing.BadSignature:
        raise Http404
    if firmado != pedido_id:
        raise Http404

    pedido = get_object_or_404(Pedido, pk=pedido_id, estado__in=['pagado', 'revision'])
    response = HttpResponse(generar_comprobante_pdf(pedido), content_type='application/pdf')
    response['Content-Disposition'] = f'attachment; filename="comprobante_{pedido.codigo_orden}.pdf"'
    response['Cache-Control'] = 'private, no-store'
    return response

"""Pruebas de seguridad. Ejecutar con:  python manage.py test tienda"""
from decimal import Decimal
from unittest.mock import patch

from django.core.cache import cache
from django.test import TestCase, override_settings

from .models import Categoria, Pedido, Producto

TASAS = {'CLP': 1.0, 'USD': 0.001, 'COP': 4.0}


@override_settings(MERCADOPAGO_ACCESS_TOKEN='TEST-token', SECURE_SSL_REDIRECT=False)
@patch('tienda.views.obtener_tasas', return_value=TASAS)
class SeguridadTests(TestCase):
    def setUp(self):
        cache.clear()
        categoria = Categoria.objects.create(nombre='Aromaterapia')
        self.producto = Producto.objects.create(
            categoria=categoria, nombre='Sueña', descripcion='x',
            precio_base_usd=Decimal('45'), stock=3)

    def _comprar(self, mp, items=None):
        mp.return_value.preference.return_value.create.return_value = {
            'status': 201, 'response': {'id': 'p1', 'init_point': 'https://mp.test/x'}}
        return self.client.post('/api/pagos/mercadopago/crear/', {
            'nombre_cliente': 'Ana', 'email': 'ana@test.cl', 'direccion': 'Calle 1',
            'ciudad': 'calama', 'pais': 'Chile', 'tipo_entrega': 'envio', 'moneda': 'CLP',
            'items': items or [{'id': self.producto.id, 'cantidad': 1, 'precio': 101}],
        }, content_type='application/json')

    def _confirmar(self, mp, pedido, monto):
        mp.return_value.payment.return_value.get.return_value = {'status': 200, 'response': {
            'status': 'approved', 'external_reference': pedido.codigo_orden,
            'currency_id': 'CLP', 'transaction_amount': monto}}
        return self.client.post('/api/pagos/mercadopago/confirmar/', {
            'payment_id': '123', 'external_reference': pedido.codigo_orden,
        }, content_type='application/json')

    @patch('tienda.views.mercadopago.SDK')
    def test_el_navegador_no_puede_fijar_el_precio(self, mp, _):
        self.assertEqual(self._comprar(mp).status_code, 201)
        self.assertEqual(Pedido.objects.get().total_clp, 45000 + 2000)

    @patch('tienda.views.mercadopago.SDK')
    def test_lineas_repetidas_no_superan_el_stock(self, mp, _):
        linea = {'id': self.producto.id, 'cantidad': 2}
        self.assertEqual(self._comprar(mp, [linea, linea]).status_code, 400)

    @patch('tienda.views.mercadopago.SDK')
    def test_monto_distinto_no_confirma(self, mp, _):
        self._comprar(mp)
        pedido = Pedido.objects.get()
        self.assertEqual(self._confirmar(mp, pedido, 101).status_code, 400)
        pedido.refresh_from_db()
        self.assertEqual(pedido.estado, 'pendiente')

    @patch('tienda.views.mercadopago.SDK')
    def test_confirmar_dos_veces_descuenta_stock_una_vez(self, mp, _):
        self._comprar(mp)
        pedido = Pedido.objects.get()
        self.assertEqual(self._confirmar(mp, pedido, 47000).status_code, 200)
        self.assertEqual(self._confirmar(mp, pedido, 47000).status_code, 200)
        self.producto.refresh_from_db()
        self.assertEqual(self.producto.stock, 2)

    @patch('tienda.views.mercadopago.SDK')
    def test_comprobante_exige_token(self, mp, _):
        self._comprar(mp)
        pedido = Pedido.objects.get()
        url = self._confirmar(mp, pedido, 47000).json()['comprobante_url']
        self.assertEqual(self.client.get(f'/api/pedidos/{pedido.id}/comprobante/').status_code, 404)
        self.assertEqual(self.client.get(url).status_code, 200)

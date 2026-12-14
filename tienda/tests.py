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


# ---------------------------------------------------------------------------
# Cuentas de clientes y búsqueda
# ---------------------------------------------------------------------------
from django.contrib.auth import get_user_model  # noqa: E402

from .models import DetallePedido  # noqa: E402


@override_settings(SECURE_SSL_REDIRECT=False)
class CuentasTests(TestCase):
    CLAVE = 'Aroma-Segura-2026'

    def setUp(self):
        cache.clear()

    def _post(self, url, datos, **extra):
        return self.client.post(url, datos, content_type='application/json', **extra)

    def _registrar(self, email='ana@test.cl'):
        return self._post('/api/cuenta/registro/',
                          {'nombre': 'Ana', 'email': email, 'password': self.CLAVE})

    def _cabecera(self, respuesta):
        return {'HTTP_AUTHORIZATION': f"Bearer {respuesta.json()['token']}"}

    def test_registro_inicia_sesion_y_yo_responde(self):
        r = self._registrar()
        self.assertEqual(r.status_code, 201)
        yo = self.client.get('/api/cuenta/yo/', **self._cabecera(r))
        self.assertEqual(yo.status_code, 200)
        self.assertEqual(yo.json()['email'], 'ana@test.cl')

    def test_contrasena_debil_o_numerica_se_rechaza(self):
        for clave in ('12345678901234', 'corta1'):
            r = self._post('/api/cuenta/registro/',
                           {'nombre': 'Ana', 'email': 'ana@test.cl', 'password': clave})
            self.assertEqual(r.status_code, 400)
        self.assertFalse(get_user_model().objects.exists())

    def test_correo_repetido_sin_importar_mayusculas(self):
        self._registrar('ana@test.cl')
        self.assertEqual(self._registrar('ANA@test.cl').status_code, 400)

    def test_login_correcto_e_incorrecto(self):
        self._registrar()
        ok = self._post('/api/cuenta/login/', {'email': 'ANA@test.cl', 'password': self.CLAVE})
        self.assertEqual(ok.status_code, 200)
        mal = self._post('/api/cuenta/login/', {'email': 'ana@test.cl', 'password': 'otra-clave-1234'})
        inexistente = self._post('/api/cuenta/login/', {'email': 'nadie@test.cl', 'password': 'otra-clave-1234'})
        self.assertEqual(mal.status_code, 400)
        self.assertEqual(mal.json(), inexistente.json())  # no revela si el correo existe

    def test_tras_varios_fallos_ni_la_clave_correcta_entra(self):
        self._registrar()
        for _ in range(5):
            self._post('/api/cuenta/login/', {'email': 'ana@test.cl', 'password': 'incorrecta-123'})
        r = self._post('/api/cuenta/login/', {'email': 'ana@test.cl', 'password': self.CLAVE})
        self.assertEqual(r.status_code, 429)

    def test_sin_token_o_token_falso_no_hay_acceso(self):
        self.assertEqual(self.client.get('/api/cuenta/yo/').status_code, 401)
        falso = {'HTTP_AUTHORIZATION': 'Bearer inventado.abc.def'}
        self.assertEqual(self.client.get('/api/cuenta/yo/', **falso).status_code, 401)

    def test_cambiar_la_contrasena_cierra_las_sesiones_anteriores(self):
        r = self._registrar()
        usuario = get_user_model().objects.get(email='ana@test.cl')
        usuario.set_password('Otra-Clave-Nueva-9')
        usuario.save()
        self.assertEqual(self.client.get('/api/cuenta/yo/', **self._cabecera(r)).status_code, 401)

    def test_cada_cliente_ve_solo_sus_pedidos(self):
        a, b = self._registrar('a@test.cl'), self._registrar('b@test.cl')
        categoria = Categoria.objects.create(nombre='Aromaterapia')
        producto = Producto.objects.create(categoria=categoria, nombre='Sueña', descripcion='x',
                                           precio_base_usd=Decimal('10'), stock=5)
        pedido = Pedido.objects.create(
            codigo_orden='JADE-PRUEBA', email='a@test.cl', estado='pagado', total=Decimal('1000'),
            usuario=get_user_model().objects.get(email='a@test.cl'))
        DetallePedido.objects.create(pedido=pedido, producto=producto, cantidad=2, precio_unitario=500)
        Pedido.objects.create(codigo_orden='JADE-SINPAGAR', email='a@test.cl', estado='pendiente',
                              usuario=get_user_model().objects.get(email='a@test.cl'))

        mios = self.client.get('/api/cuenta/pedidos/', **self._cabecera(a)).json()
        self.assertEqual([p['codigo_orden'] for p in mios], ['JADE-PRUEBA'])
        self.assertEqual(self.client.get(mios[0]['comprobante_url']).status_code, 200)
        self.assertEqual(self.client.get('/api/cuenta/pedidos/', **self._cabecera(b)).json(), [])

    @patch('tienda.views.mercadopago.SDK')
    @patch('tienda.views.obtener_tasas', return_value=TASAS)
    @override_settings(MERCADOPAGO_ACCESS_TOKEN='TEST-token')
    def test_compra_con_sesion_queda_ligada_a_la_cuenta(self, _tasas, mp):
        r = self._registrar()
        categoria = Categoria.objects.create(nombre='Aromaterapia')
        producto = Producto.objects.create(categoria=categoria, nombre='Sueña', descripcion='x',
                                           precio_base_usd=Decimal('45'), stock=3)
        mp.return_value.preference.return_value.create.return_value = {
            'status': 201, 'response': {'id': 'p1', 'init_point': 'https://mp.test/x'}}
        datos = {'nombre_cliente': 'Ana', 'email': 'ana@test.cl', 'direccion': 'Calle 1',
                 'ciudad': 'calama', 'pais': 'Chile', 'tipo_entrega': 'envio', 'moneda': 'CLP',
                 'items': [{'id': producto.id, 'cantidad': 1}]}
        self.assertEqual(self._post('/api/pagos/mercadopago/crear/', datos, **self._cabecera(r)).status_code, 201)
        self.assertEqual(Pedido.objects.get().usuario.email, 'ana@test.cl')

    def test_tener_cuenta_no_evita_el_limite_de_intentos(self):
        r = self._registrar()
        cabecera = self._cabecera(r)
        codigos = [self._post('/api/contacto/', {}, **cabecera).status_code for _ in range(6)]
        self.assertIn(429, codigos)


@override_settings(SECURE_SSL_REDIRECT=False)
@patch('tienda.serializers.obtener_tasas', return_value=TASAS)
class BusquedaTests(TestCase):
    def setUp(self):
        cache.clear()
        aroma = Categoria.objects.create(nombre='Aromaterapia')
        gema = Categoria.objects.create(nombre='Gemoterapia')
        Producto.objects.create(categoria=aroma, nombre='Mezcla Sueña', descripcion='Para dormir',
                                precio_base_usd=Decimal('10'), stock=3)
        Producto.objects.create(categoria=gema, nombre='Cuarzo rosa', descripcion='Amor y calma',
                                precio_base_usd=Decimal('8'), stock=3)
        Producto.objects.create(categoria=aroma, nombre='Mezcla Oculta', descripcion='Sueña',
                                precio_base_usd=Decimal('9'), stock=3, disponible=False)

    def _buscar(self, q):
        return self.client.get('/api/buscar/', {'q': q}).json()

    def test_ignora_tildes_y_mayusculas(self, _):
        self.assertEqual([p['nombre'] for p in self._buscar('SUENA')], ['Mezcla Sueña'])

    def test_busca_en_descripcion_y_categoria(self, _):
        self.assertEqual(len(self._buscar('calma')), 1)
        self.assertEqual(len(self._buscar('gemoterapia')), 1)

    def test_varias_palabras_deben_coincidir_todas(self, _):
        self.assertEqual(len(self._buscar('mezcla suena')), 1)
        self.assertEqual(self._buscar('mezcla cuarzo'), [])

    def test_vacio_y_productos_no_disponibles(self, _):
        self.assertEqual(self._buscar(''), [])
        self.assertEqual(self._buscar('oculta'), [])

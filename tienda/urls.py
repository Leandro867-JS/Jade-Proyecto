from django.urls import include, path
from rest_framework.routers import DefaultRouter

from .cuenta import login, mis_pedidos, registro, yo
from .views import (
    CategoriaViewSet,
    ProductoViewSet,
    buscar_productos,
    confirmar_pago_mp,
    cotizar_envio,
    crear_mensaje_contacto,
    crear_preferencia_mp,
    crear_reserva_alquimia,
    descargar_comprobante_pdf,
    resenas_producto,
    tasas_cambio,
)

router = DefaultRouter()
router.register(r'productos', ProductoViewSet, basename='producto')
router.register(r'categorias', CategoriaViewSet, basename='categoria')

urlpatterns = [
    path('productos/<int:producto_id>/resenas/', resenas_producto, name='resenas_producto'),
    path('buscar/', buscar_productos, name='buscar_productos'),
    path('cuenta/registro/', registro, name='cuenta_registro'),
    path('cuenta/login/', login, name='cuenta_login'),
    path('cuenta/yo/', yo, name='cuenta_yo'),
    path('cuenta/pedidos/', mis_pedidos, name='cuenta_pedidos'),
    path('alquimia/reservar/', crear_reserva_alquimia, name='crear_reserva_alquimia'),
    path('contacto/', crear_mensaje_contacto, name='crear_mensaje_contacto'),
    path('tasas/', tasas_cambio, name='tasas_cambio'),
    path('envios/tarifa/', cotizar_envio, name='cotizar_envio'),
    path('pagos/mercadopago/crear/', crear_preferencia_mp, name='crear_preferencia_mp'),
    path('pagos/mercadopago/confirmar/', confirmar_pago_mp, name='confirmar_pago_mp'),
    path('pedidos/<int:pedido_id>/comprobante/', descargar_comprobante_pdf, name='descargar_comprobante_pdf'),
    path('', include(router.urls)),
]

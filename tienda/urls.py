from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import (
    ProductoViewSet,
    CategoriaViewSet,
    crear_reserva_alquimia,
    resenas_producto,
    cotizar_envio,
    crear_preferencia_mp,
    confirmar_pago_mp,
    descargar_comprobante_pdf,
)

router = DefaultRouter()
router.register(r'productos', ProductoViewSet, basename='producto')
router.register(r'categorias', CategoriaViewSet, basename='categoria')

urlpatterns = [
    path('productos/<int:producto_id>/resenas/', resenas_producto, name='resenas_producto'),
    path('alquimia/reservar/', crear_reserva_alquimia, name='crear_reserva_alquimia'),
    path('envios/tarifa/', cotizar_envio, name='cotizar_envio'),
    path('pagos/mercadopago/crear/', crear_preferencia_mp, name='crear_preferencia_mp'),
    path('pagos/mercadopago/confirmar/', confirmar_pago_mp, name='confirmar_pago_mp'),
    path('pedidos/<int:pedido_id>/comprobante/', descargar_comprobante_pdf, name='descargar_comprobante_pdf'),
    path('', include(router.urls)),
]
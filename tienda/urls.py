from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import ProductoViewSet, CategoriaViewSet, crear_reserva_alquimia, resenas_producto

router = DefaultRouter()
router.register(r'productos', ProductoViewSet, basename='producto')
router.register(r'categorias', CategoriaViewSet)

urlpatterns = [
    path('productos/<int:producto_id>/resenas/', resenas_producto, name='resenas_producto'),
    path('alquimia/reservar/', crear_reserva_alquimia, name='crear_reserva_alquimia'),
    path('', include(router.urls)),
]
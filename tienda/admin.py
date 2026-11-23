from django.contrib import admin
from .models import Categoria, Producto, Pedido, DetallePedido, Resena, ReservaAlquimia

admin.site.register(Categoria)
admin.site.register(Producto)
admin.site.register(Pedido)
admin.site.register(DetallePedido)
admin.site.register(Resena)
admin.site.register(ReservaAlquimia)

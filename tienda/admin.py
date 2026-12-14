from django.contrib import admin

from .models import (
    Categoria,
    DetallePedido,
    MensajeContacto,
    Pedido,
    Producto,
    Resena,
    ReservaAlquimia,
)

admin.site.register(Categoria)
admin.site.register(Producto)
admin.site.register(MensajeContacto)


class DetalleInline(admin.TabularInline):
    model = DetallePedido
    extra = 0
    can_delete = False
    readonly_fields = ['producto', 'cantidad', 'precio_unitario']

    def has_add_permission(self, request, obj=None):
        return False


@admin.register(Pedido)
class PedidoAdmin(admin.ModelAdmin):
    list_display = ['codigo_orden', 'email', 'total', 'moneda', 'estado', 'creado_en']
    list_filter = ['estado', 'moneda']
    search_fields = ['codigo_orden', 'email', 'transaccion_id']
    # Los datos de pago no se editan a mano.
    readonly_fields = ['codigo_orden', 'subtotal', 'costo_envio', 'total', 'total_clp',
                       'moneda', 'transaccion_id', 'creado_en', 'usuario']
    inlines = [DetalleInline]


@admin.register(Resena)
class ResenaAdmin(admin.ModelAdmin):
    list_display = ['producto', 'nombre_autor', 'calificacion', 'compra_verificada', 'creado_en']
    readonly_fields = ['compra_verificada']


@admin.register(ReservaAlquimia)
class ReservaAdmin(admin.ModelAdmin):
    list_display = ['nombre', 'email', 'sesion', 'fecha', 'hora']
    readonly_fields = ['hash_sha256', 'creado_en']

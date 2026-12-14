"""
Límites de peticiones por IP (frenan spam y fuerza bruta).
Cuentan por IP aunque el visitante haya iniciado sesión: tener una cuenta no los evita.
"""
from rest_framework.throttling import SimpleRateThrottle


class _PorIp(SimpleRateThrottle):
    def get_cache_key(self, request, view):
        return self.cache_format % {'scope': self.scope, 'ident': self.get_ident(request)}


class _LimiteEscritura(_PorIp):
    """Solo cuenta las peticiones que escriben datos."""
    def allow_request(self, request, view):
        if request.method in ('GET', 'HEAD', 'OPTIONS'):
            return True
        return super().allow_request(request, view)


class LimiteReservas(_LimiteEscritura):
    scope = 'reservas'


class LimiteContacto(_LimiteEscritura):
    scope = 'contacto'


class LimiteResenas(_LimiteEscritura):
    scope = 'resenas'


class LimitePagos(_LimiteEscritura):
    scope = 'pagos'


class LimiteConfirmar(_LimiteEscritura):
    scope = 'confirmar'


class LimiteEnvios(_PorIp):
    scope = 'envios'


class LimiteBusqueda(_PorIp):
    scope = 'busqueda'


class LimiteRegistro(_PorIp):
    scope = 'registro'


class LimiteLoginMinuto(_PorIp):
    scope = 'login_min'


class LimiteLoginHora(_PorIp):
    scope = 'login_hora'


class LimiteCuenta(_PorIp):
    scope = 'cuenta'

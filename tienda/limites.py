"""Límites de peticiones por IP (frenan spam y fuerza bruta). Las lecturas no se limitan."""
from rest_framework.throttling import AnonRateThrottle


class _LimiteEscritura(AnonRateThrottle):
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


class LimiteEnvios(AnonRateThrottle):
    scope = 'envios'
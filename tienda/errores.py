from rest_framework.exceptions import Throttled
from rest_framework.views import exception_handler


def manejar_error(exc, context):
    respuesta = exception_handler(exc, context)
    if respuesta is not None and isinstance(exc, Throttled):
        respuesta.data = {'error': 'Demasiados intentos. Espera un momento antes de volver a probar.'}
    return respuesta
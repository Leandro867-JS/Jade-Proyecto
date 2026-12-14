"""
Sesión de clientes con un token firmado por el servidor (sin paquetes extra).
- Vence a los 7 días.
- Se invalida solo si el cliente cambia su contraseña.
- Un token alterado o vencido se trata como "sin sesión".
"""
from django.contrib.auth import get_user_model
from django.core import signing
from django.utils.crypto import constant_time_compare, salted_hmac
from rest_framework.authentication import BaseAuthentication, get_authorization_header

SAL_SESION = 'sesion-cliente'
VIGENCIA_SESION = 60 * 60 * 24 * 7  # 7 días


def _huella(usuario):
    # Cambia cuando cambia la contraseña; no revela nada de ella.
    return salted_hmac(SAL_SESION, usuario.password, algorithm='sha256').hexdigest()[:16]


def crear_token(usuario):
    return signing.dumps({'u': usuario.pk, 'h': _huella(usuario)}, salt=SAL_SESION)


class TokenFirmado(BaseAuthentication):
    def authenticate(self, request):
        partes = get_authorization_header(request).split()
        if len(partes) != 2 or partes[0].lower() != b'bearer':
            return None
        try:
            datos = signing.loads(partes[1].decode(), salt=SAL_SESION, max_age=VIGENCIA_SESION)
            usuario = get_user_model().objects.filter(pk=datos['u'], is_active=True).first()
        except (signing.BadSignature, UnicodeError, KeyError, TypeError):
            return None
        if usuario is None or not constant_time_compare(datos.get('h', ''), _huella(usuario)):
            return None
        return (usuario, None)

    def authenticate_header(self, request):
        return 'Bearer'  # hace que las rutas protegidas respondan 401

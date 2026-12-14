import os

from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path, re_path
from django.views.static import serve

# En producción conviene una ruta distinta de /admin/ (variable ADMIN_URL).
ADMIN_URL = os.environ.get('ADMIN_URL', 'admin/').strip('/') + '/'

urlpatterns = [
    path(ADMIN_URL, admin.site.urls),
    path('api/', include('tienda.urls')),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
elif os.environ.get('SERVIR_MEDIA') == '1':
    # Solo para la demo en la nube: sirve las fotos de productos que vienen en el repositorio.
    urlpatterns += [
        re_path(r'^media/(?P<path>.*)$', serve, {'document_root': settings.MEDIA_ROOT}),
    ]

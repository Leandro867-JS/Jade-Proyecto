#!/usr/bin/env bash
# Render ejecuta esto en cada despliegue.
set -o errexit

pip install -r requirements.txt
python manage.py collectstatic --no-input
python manage.py migrate --no-input

# Carga el catálogo (datos.json) solo si la base de datos todavía no tiene productos.
if [ -f datos.json ]; then
  if ! python manage.py shell -c "import sys; from tienda.models import Producto; sys.exit(0 if Producto.objects.exists() else 1)"; then
    python manage.py loaddata datos.json
  fi
fi

# Crea el administrador (usa DJANGO_SUPERUSER_*). Si ya existe, sigue sin error.
python manage.py createsuperuser --no-input || true

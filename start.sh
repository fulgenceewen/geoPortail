#!/bin/bash
set -e

cd config

echo "==> Activation PostGIS..."
python - <<'PYEOF'
import os, django
os.environ['DJANGO_SETTINGS_MODULE'] = 'config.settings'
django.setup()
from django.db import connection
with connection.cursor() as c:
    c.execute("CREATE EXTENSION IF NOT EXISTS postgis")
    c.execute("CREATE EXTENSION IF NOT EXISTS postgis_topology")
print("PostGIS OK")
PYEOF

echo "==> Migrations..."
python manage.py migrate --noinput

echo "==> Fichiers statiques..."
python manage.py collectstatic --noinput

echo "==> Utilisateurs et roles..."
python manage.py setup_railway

echo "==> Chargement des donnees terrain (99 infrastructures)..."
python manage.py loaddata geoPortail/fixtures/donnees_abobo.json || echo "Donnees deja chargees"

echo "==> Lancement Gunicorn..."
exec gunicorn config.wsgi:application \
    --bind 0.0.0.0:${PORT:-8000} \
    --workers 2 \
    --timeout 120

#!/bin/bash
# ============================================================
#  Script de lancement — Géoportail ISE Abobo
#  M. KOFFI Kpo N'Gboli Fulgence — Master II IASIG 2027
# ============================================================

cd "$(dirname "$0")"

echo "========================================"
echo "  Géoportail ISE — Commune d'Abobo"
echo "========================================"

# Activation de l'environnement virtuel
source venv/bin/activate

# Collecte des fichiers statiques
echo "[1/3] Collecte des fichiers statiques..."
cd config
python manage.py collectstatic --noinput --clear -v 0

# Vérification de la base de données
echo "[2/3] Vérification de la base de données..."
python manage.py check

# Récupération de l'IP locale
IP=$(hostname -I | awk '{print $1}')

echo "[3/3] Lancement du serveur Gunicorn..."
echo ""
echo "  ✅ Géoportail accessible sur :"
echo "     http://localhost:8000"
echo "     http://${IP}:8000   ← pour le jury / réseau local"
echo ""
echo "  Comptes disponibles :"
echo "     admin          / admin2026    (Super Admin)"
echo "     administrateur / Admin2026CI  (Administrateur)"
echo "     agent          / agent2026    (Agent Mairie)"
echo ""
echo "  Appuyez sur Ctrl+C pour arrêter."
echo "========================================"

# Lancement Gunicorn — 4 workers, port 8000
gunicorn config.wsgi:application \
    --bind 0.0.0.0:8000 \
    --workers 4 \
    --timeout 120 \
    --access-logfile - \
    --error-logfile -

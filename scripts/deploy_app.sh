#!/usr/bin/env bash
# Déploie une API Python et la lance avec PM2.
#
# Usage : deploy_app.sh <dossier dans srcs/> <nom PM2>
#   ex. : deploy_app.sh inventory-app inventory_app
#
# Les variables d'environnement de l'API (transmises par le Vagrantfile)
# doivent être définies dans l'environnement au moment de l'appel :
# PM2 les enregistre avec le processus.
set -euo pipefail

APP_DIR="$1"
PM2_NAME="$2"
SRC="/vagrant/srcs/$APP_DIR"
DEST="/opt/crud-master/srcs/$APP_DIR"

# 1. Copie du code hors du dossier partagé /vagrant :
#    - le dossier partagé VirtualBox ne gère pas les liens symboliques
#      dont un venv a besoin ;
#    - on exclut le venv/ de la machine hôte (créé sous WSL, inutilisable ici).
echo ">>> [$PM2_NAME] Copie du code vers $DEST"
mkdir -p "$DEST"
rsync -a --delete --exclude venv/ --exclude __pycache__/ "$SRC/" "$DEST/"

# 2. Environnement virtuel Python propre à l'API
echo ">>> [$PM2_NAME] Installation des dépendances Python"
[ -d "$DEST/venv" ] || python3 -m venv "$DEST/venv"
"$DEST/venv/bin/pip" install -q --upgrade pip
"$DEST/venv/bin/pip" install -q -r "$DEST/requirements.txt"

# 3. Lancement avec PM2 (on supprime l'ancien processus pour que
#    les variables d'environnement soient bien mises à jour)
echo ">>> [$PM2_NAME] Démarrage avec PM2"
pm2 delete "$PM2_NAME" >/dev/null 2>&1 || true
cd "$DEST"
PYTHONUNBUFFERED=1 pm2 start server.py \
  --name "$PM2_NAME" \
  --interpreter "$DEST/venv/bin/python" \
  --time

# 4. Sauvegarde de la liste des processus + démarrage automatique au boot
pm2 save
pm2 startup systemd -u root --hp /root >/dev/null

pm2 list

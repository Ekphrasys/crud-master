#!/usr/bin/env bash
# Outils communs aux 3 VM : Python 3 + venv, rsync, Node.js 20 et PM2.
# Exécuté en root par Vagrant. Peut être relancé sans risque (idempotent).
set -euo pipefail
export DEBIAN_FRONTEND=noninteractive

echo ">>> [common] Paquets de base"
apt-get update -qq
apt-get install -y -qq python3 python3-venv python3-pip rsync curl ca-certificates gnupg >/dev/null

# Le Node.js des dépôts Ubuntu 22.04 (v12) est trop ancien pour PM2 :
# on ajoute le dépôt officiel NodeSource (Node.js 20 LTS).
if ! command -v node >/dev/null || [ "$(node -v | cut -d. -f1 | tr -d v)" -lt 18 ]; then
  echo ">>> [common] Installation de Node.js 20"
  mkdir -p /etc/apt/keyrings
  curl -fsSL https://deb.nodesource.com/gpgkey/nodesource-repo.gpg.key \
    | gpg --dearmor --yes -o /etc/apt/keyrings/nodesource.gpg
  echo "deb [signed-by=/etc/apt/keyrings/nodesource.gpg] https://deb.nodesource.com/node_20.x nodistro main" \
    > /etc/apt/sources.list.d/nodesource.list
  apt-get update -qq
  apt-get install -y -qq nodejs >/dev/null
fi

if ! command -v pm2 >/dev/null; then
  echo ">>> [common] Installation de PM2"
  npm install -g pm2 --silent
fi

echo ">>> [common] OK : $(python3 --version), node $(node -v), pm2 $(pm2 -v)"

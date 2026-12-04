#!/usr/bin/env bash
# Installe PostgreSQL et crée un utilisateur + une base dont il est propriétaire.
#
# Usage : setup_postgres.sh <utilisateur> <mot de passe> <base>
# Idempotent : si l'utilisateur ou la base existent déjà, ils sont conservés
# (le mot de passe est simplement remis à jour).
set -euo pipefail
export DEBIAN_FRONTEND=noninteractive

DB_USER="$1"
DB_PASSWORD="$2"
DB_NAME="$3"

echo ">>> [postgres] Installation"
apt-get install -y -qq postgresql >/dev/null
systemctl enable --now postgresql

cd /tmp # évite l'avertissement "could not change directory" de psql
as_postgres() { sudo -u postgres psql -v ON_ERROR_STOP=1 -tAc "$1"; }

if [ "$(as_postgres "SELECT 1 FROM pg_roles WHERE rolname = '$DB_USER'")" = "1" ]; then
  echo ">>> [postgres] Utilisateur $DB_USER déjà présent, mise à jour du mot de passe"
  as_postgres "ALTER USER \"$DB_USER\" WITH PASSWORD '$DB_PASSWORD';"
else
  echo ">>> [postgres] Création de l'utilisateur $DB_USER"
  as_postgres "CREATE USER \"$DB_USER\" WITH PASSWORD '$DB_PASSWORD';"
fi

if [ "$(as_postgres "SELECT 1 FROM pg_database WHERE datname = '$DB_NAME'")" = "1" ]; then
  echo ">>> [postgres] Base $DB_NAME déjà présente"
else
  echo ">>> [postgres] Création de la base $DB_NAME"
  as_postgres "CREATE DATABASE \"$DB_NAME\" OWNER \"$DB_USER\";"
fi

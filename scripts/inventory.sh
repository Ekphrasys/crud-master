#!/usr/bin/env bash
# Provisioning d'inventory-vm : PostgreSQL (movies_db) + inventory-app.
# Les variables INVENTORY_* sont transmises par le Vagrantfile (depuis le .env).
set -euo pipefail

bash /vagrant/scripts/setup_postgres.sh \
  "$INVENTORY_DB_USER" "$INVENTORY_DB_PASSWORD" "$INVENTORY_DB_NAME"

bash /vagrant/scripts/deploy_app.sh inventory-app inventory_app

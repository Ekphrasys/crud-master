#!/usr/bin/env bash
# Provisioning de billing-vm : PostgreSQL (billing_db) + RabbitMQ + billing-app.
# Les variables BILLING_* et RABBITMQ_* sont transmises par le Vagrantfile.
set -euo pipefail
export DEBIAN_FRONTEND=noninteractive

# ----- PostgreSQL -----
bash /vagrant/scripts/setup_postgres.sh \
  "$BILLING_DB_USER" "$BILLING_DB_PASSWORD" "$BILLING_DB_NAME"

# ----- RabbitMQ -----
echo ">>> [rabbitmq] Installation"
apt-get install -y -qq rabbitmq-server >/dev/null
systemctl enable --now rabbitmq-server

# Utilisateur dédié : "guest" ne peut se connecter que depuis localhost,
# or la Gateway se connecte depuis gateway-vm.
if rabbitmqctl -q list_users | awk '{print $1}' | grep -qx "$RABBITMQ_USER"; then
  echo ">>> [rabbitmq] Utilisateur $RABBITMQ_USER déjà présent, mise à jour du mot de passe"
  rabbitmqctl -q change_password "$RABBITMQ_USER" "$RABBITMQ_PASSWORD"
else
  echo ">>> [rabbitmq] Création de l'utilisateur $RABBITMQ_USER"
  rabbitmqctl -q add_user "$RABBITMQ_USER" "$RABBITMQ_PASSWORD"
fi
rabbitmqctl -q set_permissions -p / "$RABBITMQ_USER" ".*" ".*" ".*"
rabbitmqctl -q set_user_tags "$RABBITMQ_USER" administrator

# Interface web (http://<BILLING_VM_IP>:15672) pour publier des messages à la main
rabbitmq-plugins -q enable rabbitmq_management

# ----- Billing API -----
bash /vagrant/scripts/deploy_app.sh billing-app billing_app

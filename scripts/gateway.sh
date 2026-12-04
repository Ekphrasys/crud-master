#!/usr/bin/env bash
# Provisioning de gateway-vm : uniquement l'api-gateway.
# Les variables (GATEWAY_PORT, INVENTORY_APP_HOST, RABBITMQ_*...) sont
# transmises par le Vagrantfile, avec les IP d'inventory-vm et de billing-vm.
set -euo pipefail

bash /vagrant/scripts/deploy_app.sh api-gateway api_gateway

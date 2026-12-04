# -*- mode: ruby -*-
# vi: set ft=ruby :
#
# Crée les 3 VM de l'infrastructure crud-master :
#   gateway-vm   : api-gateway
#   inventory-vm : inventory-app + PostgreSQL (movies_db)
#   billing-vm   : billing-app + PostgreSQL (billing_db) + RabbitMQ
#
# Toutes les valeurs (IP, ports, identifiants) viennent du fichier .env.

# ---------------------------------------------------------------
# Lecture du .env (format CLE=valeur, lignes # ignorées)
# ---------------------------------------------------------------
def load_env(path)
  abort "Fichier #{path} introuvable" unless File.exist?(path)
  File.readlines(path).each_with_object({}) do |line, env|
    line = line.strip
    next if line.empty? || line.start_with?("#")
    key, value = line.split("=", 2)
    env[key.strip] = value.to_s.strip
  end
end

ENV_FILE = File.join(__dir__, ".env")
ENV_VARS = load_env(ENV_FILE)

# Variables RabbitMQ, partagées par la Gateway et la Billing API
RABBITMQ_VARS = %w[RABBITMQ_PORT RABBITMQ_USER RABBITMQ_PASSWORD RABBITMQ_QUEUE]

# Ne garde que les variables listées
def pick(*keys)
  keys.flatten.to_h { |k| [k, ENV_VARS.fetch(k) { abort "Variable #{k} absente du .env" }] }
end

# ---------------------------------------------------------------
# Variables transmises à chaque VM.
# Chaque VM ne reçoit QUE ce dont elle a besoin, et les adresses
# "localhost" du développement local sont remplacées par les IP des VM.
# ---------------------------------------------------------------
GATEWAY_ENV = pick(%w[GATEWAY_PORT INVENTORY_APP_PORT], RABBITMQ_VARS).merge(
  "INVENTORY_APP_HOST" => ENV_VARS["INVENTORY_VM_IP"],  # inventory-app tourne sur inventory-vm
  "RABBITMQ_HOST"      => ENV_VARS["BILLING_VM_IP"],    # RabbitMQ tourne sur billing-vm
)

INVENTORY_ENV = pick(%w[
  INVENTORY_APP_PORT INVENTORY_DB_PORT
  INVENTORY_DB_NAME INVENTORY_DB_USER INVENTORY_DB_PASSWORD
]).merge(
  "INVENTORY_DB_HOST" => "localhost",                    # base sur la même VM
)

BILLING_ENV = pick(%w[
  BILLING_DB_PORT BILLING_DB_NAME BILLING_DB_USER BILLING_DB_PASSWORD
], RABBITMQ_VARS).merge(
  "BILLING_DB_HOST" => "localhost",                      # base sur la même VM
  "RABBITMQ_HOST"   => "localhost",                      # RabbitMQ sur la même VM
)

# ---------------------------------------------------------------
# Définition des VM
# ---------------------------------------------------------------
Vagrant.configure("2") do |config|
  # Ubuntu 22.04, même version que ton WSL ; les boxes "bento" incluent
  # les Guest Additions VirtualBox (nécessaires au dossier partagé /vagrant)
  config.vm.box = "bento/ubuntu-22.04"
  config.vm.box_check_update = false

  # Le projet est monté dans /vagrant sur chaque VM ; les scripts copient
  # ensuite le code de chaque API dans /opt/crud-master (voir scripts/)
  config.vm.synced_folder ".", "/vagrant"

  config.vm.provider "virtualbox" do |vb|
    vb.memory = 1024
    vb.cpus = 1
    vb.linked_clone = true # les 3 VM partagent le même disque de base : plus rapide
  end

  # Outils communs (Python, Node.js, PM2) sur toutes les VM
  config.vm.provision "common", type: "shell", path: "scripts/common.sh"

  # ------------------------- inventory-vm -------------------------
  config.vm.define "inventory-vm" do |vm|
    vm.vm.hostname = "inventory-vm"
    vm.vm.network "private_network", ip: ENV_VARS["INVENTORY_VM_IP"]
    vm.vm.provider("virtualbox") { |vb| vb.name = "crud-master-inventory-vm" }
    vm.vm.provision "inventory", type: "shell", path: "scripts/inventory.sh", env: INVENTORY_ENV
  end

  # -------------------------- billing-vm --------------------------
  config.vm.define "billing-vm" do |vm|
    vm.vm.hostname = "billing-vm"
    vm.vm.network "private_network", ip: ENV_VARS["BILLING_VM_IP"]
    vm.vm.provider("virtualbox") { |vb| vb.name = "crud-master-billing-vm" }
    vm.vm.provision "billing", type: "shell", path: "scripts/billing.sh", env: BILLING_ENV
  end

  # -------------------------- gateway-vm --------------------------
  # Définie en dernier : `vagrant up` la démarre une fois les deux
  # services prêts (elle fonctionnerait quand même sans, mais les
  # premières requêtes échoueraient).
  config.vm.define "gateway-vm", primary: true do |vm|
    vm.vm.hostname = "gateway-vm"
    vm.vm.network "private_network", ip: ENV_VARS["GATEWAY_VM_IP"]
    vm.vm.provider("virtualbox") { |vb| vb.name = "crud-master-gateway-vm" }
    vm.vm.provision "gateway", type: "shell", path: "scripts/gateway.sh", env: GATEWAY_ENV
  end
end

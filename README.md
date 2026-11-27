# crud-master

Infrastructure microservices pour une plateforme de streaming de films :
une **API Gateway** qui route les requêtes vers une **Inventory API** (HTTP)
et une **Billing API** (RabbitMQ), chacune dans sa propre VM.

> 🚧 README en cours de rédaction : il sera complété au fil du projet.

## Architecture

| VM | Contenu |
|---|---|
| `gateway-vm` | api-gateway |
| `inventory-vm` | inventory-app + PostgreSQL (`movies_db`) |
| `billing-vm` | billing-app + PostgreSQL (`billing_db`) + RabbitMQ |

## Variables d'environnement

Toutes définies dans [`.env`](.env) :

| Variable | Rôle |
|---|---|
| `GATEWAY_VM_IP`, `INVENTORY_VM_IP`, `BILLING_VM_IP` | IP privées des VM |
| `GATEWAY_PORT` | Port d'écoute de la Gateway |
| `INVENTORY_APP_HOST`, `INVENTORY_APP_PORT` | Adresse de l'Inventory API |
| `INVENTORY_DB_*` | Connexion à `movies_db` |
| `BILLING_DB_*` | Connexion à `billing_db` |
| `RABBITMQ_HOST`, `RABBITMQ_PORT`, `RABBITMQ_USER`, `RABBITMQ_PASSWORD` | Connexion à RabbitMQ |
| `RABBITMQ_QUEUE` | Nom de la file (`billing_queue`) |

## Lancer le projet

_À compléter._

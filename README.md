# crud-master

Infrastructure microservices pour une plateforme de streaming de films.

Une **API Gateway** reçoit toutes les requêtes et les route vers deux services :

- l'**Inventory API**, en HTTP : un CRUD des films stockés dans PostgreSQL ;
- la **Billing API**, via **RabbitMQ** : elle traite les commandes de façon asynchrone et les enregistre dans PostgreSQL.

Chaque brique tourne dans sa propre machine virtuelle, créée par Vagrant.

```
                         ┌──────────────── gateway-vm (192.168.56.10) ───┐
   Client                │                                                │
 (Postman, curl) ──HTTP──┼─▶  api-gateway :3000                           │
                         │      │                    │                    │
                         └──────┼────────────────────┼────────────────────┘
                     HTTP       │                    │  AMQP (publication)
               /api/movies/*    │                    │  /api/billing
                                ▼                    ▼
 ┌──── inventory-vm (192.168.56.11) ───┐   ┌──── billing-vm (192.168.56.12) ─────────────┐
 │  inventory-app :8080                │   │  RabbitMQ :5672 ── billing_queue            │
 │        │ SQLAlchemy                 │   │        │ consommation (ack manuel)          │
 │        ▼                            │   │        ▼                                    │
 │  PostgreSQL : movies_db.movies      │   │  billing-app ──▶ PostgreSQL : billing_db.orders │
 └─────────────────────────────────────┘   └─────────────────────────────────────────────┘
```

---

## Stack

| Rôle | Technologie |
|---|---|
| APIs | Python 3.10, **Flask** (Gateway, Inventory), **SQLAlchemy** (ORM) |
| Base de données | **PostgreSQL** 14 |
| File de messages | **RabbitMQ**, client Python **pika** |
| Proxy HTTP (Gateway → Inventory) | **requests** |
| Gestion des processus | **PM2** (Node.js 20) |
| Machines virtuelles | **Vagrant** + **VirtualBox**, box `bento/ubuntu-22.04` |
| Tests | **Postman** (collection exportée dans `postman/`) |
| Documentation de l'API | **OpenAPI 3** (`docs/openapi.yaml`) |

---

## Structure du projet

```
.
├── .env                      # TOUTES les variables (IP, ports, identifiants)
├── Vagrantfile               # Crée les 3 VM et leur transmet les variables
├── README.md
├── docs/
│   └── openapi.yaml          # Documentation OpenAPI de la Gateway
├── postman/
│   └── crud-master.postman_collection.json
├── scripts/                  # Provisioning des VM (lancés par Vagrant)
│   ├── common.sh             #   Python, venv, Node.js 20, PM2 (toutes les VM)
│   ├── setup_postgres.sh     #   PostgreSQL + utilisateur + base
│   ├── deploy_app.sh         #   copie d'une API, venv, lancement PM2
│   ├── inventory.sh          #   inventory-vm
│   ├── billing.sh            #   billing-vm (+ RabbitMQ)
│   └── gateway.sh            #   gateway-vm
└── srcs/
    ├── api-gateway/
    │   ├── app/  (config.py, movies_proxy.py, billing.py)
    │   ├── requirements.txt
    │   └── server.py
    ├── inventory-app/
    │   ├── app/  (config.py, models.py, routes.py)
    │   ├── requirements.txt
    │   └── server.py
    └── billing-app/
        ├── app/  (config.py, database.py, models.py, consumer.py)
        ├── requirements.txt
        └── server.py
```

---

## Prérequis

- [VirtualBox](https://www.virtualbox.org/) 7.x
- [Vagrant](https://developer.hashicorp.com/vagrant/install) 2.4 ou plus récent
- Environ 3 Go de RAM libre (1 Go par VM) et une connexion Internet pour le premier lancement
- [Postman](https://www.postman.com/downloads/), en **version desktop** : la version web ne peut pas joindre `localhost` ni les IP privées des VM

---

## Lancer l'infrastructure

Depuis la racine du projet :

```bash
vagrant up                      # crée et configure les 3 VM (15-20 min la 1re fois)
vagrant status                  # état des 3 VM
vagrant ssh <nom-de-la-vm>      # gateway-vm | inventory-vm | billing-vm
```

`vagrant up` démarre les VM dans cet ordre : `inventory-vm`, `billing-vm`, puis `gateway-vm`. Sur chaque VM, Vagrant exécute `scripts/common.sh`, puis le script propre à la VM. Ce script installe les dépendances, crée la base et lance l'API avec PM2.

| Service | Adresse depuis la machine hôte |
|---|---|
| **API Gateway** (point d'entrée) | http://192.168.56.10:3000 |
| Inventory API (accès direct, pour le débogage) | http://192.168.56.11:8080 |
| Interface web RabbitMQ | http://192.168.56.12:15672, avec `RABBITMQ_USER` / `RABBITMQ_PASSWORD` |

Autres commandes utiles :

```bash
vagrant halt          # éteint les VM, qu'on peut rallumer avec `vagrant up`
vagrant provision     # rejoue les scripts, par exemple après une modification du code
vagrant destroy -f    # supprime les VM
```

### Gérer les APIs avec PM2

Dans une VM (`vagrant ssh <vm>`) :

| VM | Nom PM2 |
|---|---|
| gateway-vm | `api_gateway` |
| inventory-vm | `inventory_app` |
| billing-vm | `billing_app` |

```bash
sudo pm2 list                   # liste les applications
sudo pm2 stop <app_name>        # arrête une application
sudo pm2 start <app_name>       # la redémarre
sudo pm2 logs <app_name>        # affiche ses logs
```

PM2 est enregistré comme service systemd (`pm2-root`) : les APIs redémarrent automatiquement avec la VM.

---

## Tester

### 1. Les deux APIs, avec Postman

1. Importer `postman/crud-master.postman_collection.json`.
2. Lancer la collection avec le **Collection Runner**, dans l'ordre.

La variable de collection `baseUrl` pointe déjà vers la Gateway (`http://192.168.56.10:3000`). En développement local, la remplacer par `http://localhost:3000`.

La collection contient **24 requêtes** :
- de 0 à 20, l'**Inventory API** : les 7 routes, cas d'erreur compris (400, 404), plus les requêtes de l'audit avec slash final ;
- de 21 à 23, la **Billing API** : `POST /api/billing`, avec des valeurs en texte et en nombres, et un corps invalide.

Elle commence par vider la table `movies`, donc on peut la relancer autant de fois qu'on veut. Elle se termine en laissant le film « A new movie » en base, pour la vérification avec `psql`.

### 2. Billing API, à travers la Gateway

```bash
curl -X POST http://192.168.56.10:3000/api/billing/ \
  -H "Content-Type: application/json" \
  -d '{"user_id": "3", "number_of_items": "5", "total_amount": "180"}'
# -> {"message": "Message posted"}
```

Vérifier la table `orders` :

```bash
vagrant ssh billing-vm -c "sudo -u postgres psql -d billing_db -c 'SELECT * FROM orders;'"
```

On peut aussi publier directement dans la file depuis l'interface web RabbitMQ : **Queues**, puis `billing_queue`, puis **Publish message**.

### 3. Résilience : commande passée pendant que la Billing API est arrêtée

```bash
vagrant ssh billing-vm
sudo pm2 stop billing_app
```

Envoyer une commande via la Gateway, comme au point 2. La Gateway répond **`Message posted`**, mais la table `orders` n'est **pas** mise à jour : le message attend dans `billing_queue`.

```bash
sudo pm2 start billing_app
```

Au redémarrage, la Billing API traite les messages en attente, et la commande apparaît dans `orders`.

### 4. Consulter les bases avec psql

> ⚠️ **Noms des bases.** Le projet suit le sujet : la base de l'Inventory API s'appelle **`movies_db`** et celle de la Billing API **`billing_db`**. Les tables s'appellent `movies` et `orders`. Ces noms se règlent dans le `.env` (`INVENTORY_DB_NAME`, `BILLING_DB_NAME`).

Pour l'Inventory API :

```bash
vagrant ssh inventory-vm
sudo -i -u postgres
psql
\l                    -- movies_db apparaît dans la liste
\c movies_db
TABLE movies;
```

Pour la Billing API :

```bash
vagrant ssh billing-vm
sudo -i -u postgres
psql
\l                    -- billing_db apparaît dans la liste
\c billing_db
TABLE orders;
```

---

## Documentation de l'API

La Gateway est documentée au format **OpenAPI 3** dans [`docs/openapi.yaml`](docs/openapi.yaml). Le fichier décrit chaque route, ses paramètres, des exemples et tous les codes de réponse.

Pour la consulter de façon interactive, deux options :
- coller le contenu du fichier dans [Swagger Editor](https://editor.swagger.io/) ;
- l'importer dans [SwaggerHub](https://app.swaggerhub.com/) (*Create New*, puis *Import and Document API*).

### Résumé des routes de la Gateway

| Méthode | Route | Description | Codes |
|---|---|---|---|
| GET | `/api/movies` | Liste des films | 200 |
| GET | `/api/movies?title=xxx` | Films dont le titre contient `xxx` (insensible à la casse) | 200 |
| POST | `/api/movies` | Crée un film (`title` obligatoire, `description` facultative) | 200, 400 |
| DELETE | `/api/movies` | Supprime tous les films | 200 |
| GET | `/api/movies/:id` | Un film | 200, 404 |
| PUT | `/api/movies/:id` | Mise à jour partielle | 200, 400, 404 |
| DELETE | `/api/movies/:id` | Supprime un film | 200, 404 |
| POST | `/api/billing` | Publie une commande dans RabbitMQ | 200, 400, 503 |

Si l'Inventory API est injoignable, la Gateway répond `502` sur les routes `/api/movies`.

Les routes `/api/movies` et `/api/billing` acceptent aussi un slash final (`/api/movies/`, `/api/billing/`).

La création d'un film renvoie `200` et non `201 Created`, qui serait le code REST habituel : c'est le code attendu par la grille d'audit.

---

## Variables d'environnement

Toutes les variables sont définies dans [`.env`](.env). **Aucun identifiant n'est écrit en dur dans le code.**

| Variable | Utilisée par | Rôle |
|---|---|---|
| `GATEWAY_VM_IP`, `INVENTORY_VM_IP`, `BILLING_VM_IP` | Vagrantfile | IP privées des 3 VM |
| `GATEWAY_PORT` | api-gateway | Port d'écoute de la Gateway (3000) |
| `INVENTORY_APP_HOST` | api-gateway | Adresse de l'Inventory API |
| `INVENTORY_APP_PORT` | api-gateway, inventory-app | Port de l'Inventory API (8080) |
| `INVENTORY_DB_HOST`, `INVENTORY_DB_PORT` | inventory-app | Adresse de PostgreSQL |
| `INVENTORY_DB_NAME`, `INVENTORY_DB_USER`, `INVENTORY_DB_PASSWORD` | inventory-app, scripts | Base `movies_db` et son utilisateur |
| `BILLING_DB_HOST`, `BILLING_DB_PORT` | billing-app | Adresse de PostgreSQL |
| `BILLING_DB_NAME`, `BILLING_DB_USER`, `BILLING_DB_PASSWORD` | billing-app, scripts | Base `billing_db` et son utilisateur |
| `RABBITMQ_HOST`, `RABBITMQ_PORT` | api-gateway, billing-app | Adresse de RabbitMQ |
| `RABBITMQ_USER`, `RABBITMQ_PASSWORD` | api-gateway, billing-app, scripts | Utilisateur RabbitMQ dédié |
| `RABBITMQ_QUEUE` | api-gateway, billing-app | Nom de la file (`billing_queue`) |

**Comment les variables arrivent jusqu'aux APIs.** Le `Vagrantfile` lit le `.env`, puis transmet à chaque VM **uniquement les variables dont elle a besoin**. Au passage, il remplace les adresses `localhost` du développement local par les IP des VM. Par exemple, sur `gateway-vm`, `INVENTORY_APP_HOST` vaut `192.168.56.11` et `RABBITMQ_HOST` vaut `192.168.56.12`. Les scripts lancent ensuite chaque API avec PM2, qui conserve ces variables avec le processus.

**Remarque sur la sécurité.** Le `.env` est versionné parce que le sujet l'exige. Dans un vrai projet, on versionnerait un `.env.example` avec des valeurs factices, et `.env` serait listé dans le `.gitignore`.

---

## Développement local (sans VM)

Chaque API peut aussi tourner directement sur la machine, si PostgreSQL et RabbitMQ y sont installés (par exemple sous WSL Ubuntu). Les valeurs par défaut du `.env` pointent vers `localhost`.

```bash
# une fois : bases et utilisateurs (identifiants du .env)
sudo -u postgres psql -c "CREATE USER inventory_user WITH PASSWORD 'inventory_pass';"
sudo -u postgres psql -c "CREATE DATABASE movies_db OWNER inventory_user;"
sudo -u postgres psql -c "CREATE USER billing_user WITH PASSWORD 'billing_pass';"
sudo -u postgres psql -c "CREATE DATABASE billing_db OWNER billing_user;"
sudo rabbitmqctl add_user billing_mq_user billing_mq_pass
sudo rabbitmqctl set_permissions -p / billing_mq_user ".*" ".*" ".*"

# pour chaque API, dans son propre terminal
cd srcs/inventory-app            # ou billing-app, api-gateway
python3 -m venv venv && source venv/bin/activate
pip install -r requirements.txt
python server.py
```

Chaque API a son **propre environnement virtuel** (`venv/`, exclu de git) pour isoler ses dépendances. Une vraie variable d'environnement est prioritaire sur le `.env`, ce qui permet par exemple de lancer `INVENTORY_APP_PORT=8081 python server.py` si le port est déjà pris.

---

## Choix de conception

### Architecture

- **Une VM par rôle.** Chaque service est isolé avec ses dépendances, comme sur des serveurs distincts. La Gateway n'a ni base ni RabbitMQ : elle ne fait que router.
- **Une base par service.** `movies_db` et `billing_db` sont séparées, et aucun service n'accède aux données d'un autre.
- **Configuration uniquement par variables d'environnement.** Le même code tourne en local et dans les VM : seules les variables changent. Chaque API lit sa configuration dans `app/config.py`. Si une variable obligatoire manque, l'API s'arrête au démarrage avec un message clair.

### API Gateway

- **Proxy transparent pour `/api/movies`.** La Gateway transmet méthode, chemin, paramètres et corps sans rien vérifier, et renvoie exactement le code, le corps et le `Content-Type` reçus de l'Inventory API.
- **Découplage par RabbitMQ pour `/api/billing`.** La Gateway ne contacte jamais la Billing API : elle publie un message et répond tout de suite. C'est ce qui lui permet de répondre « succès » même quand la Billing API est arrêtée.
- **Aucune commande perdue côté publication.** La file est **durable**, les messages sont **persistants** (écrits sur disque, ils survivent à un redémarrage de RabbitMQ), et la Gateway active les **publisher confirms** : elle ne répond « Message posted » qu'une fois que RabbitMQ a confirmé avoir le message.
- **Une connexion RabbitMQ par requête.** Une connexion pika (`BlockingConnection`) ne doit pas être partagée entre threads, et Flask traite les requêtes en parallèle.

### Billing API

- **Ack manuel, envoyé après le commit en base.** Si l'API plante entre la réception d'un message et son enregistrement, RabbitMQ n'a pas reçu d'ack : il redonnera le message au prochain démarrage.
- **Traitement des erreurs.** Un message **mal formé** est rejeté sans être remis en file (`requeue=False`), sinon il reviendrait en boucle à l'infini. Une **erreur de base de données** remet le message en file (`requeue=True`) pour qu'il soit retraité plus tard.
- **`prefetch_count=1`.** RabbitMQ n'envoie qu'un message à la fois, et le suivant seulement après l'ack du précédent.
- **Reconnexion automatique** si RabbitMQ est injoignable, car l'ordre de démarrage des services n'est pas garanti.
- **Montants en `Numeric(10, 2)`** et non en `float`, pour éviter les erreurs d'arrondi sur l'argent.

### Inventory API

- **Validation des entrées.** Le titre doit être un texte non vide. Un JSON invalide renvoie `400` avec un message clair, au lieu d'une erreur serveur.
- **`PUT` en mise à jour partielle.** Seuls les champs envoyés sont modifiés.
- **Erreurs toujours au format JSON** (`{"error": "..."}`), y compris les 404 et 405 générés par Flask lui-même.

### Vagrant et provisioning

- **Scripts idempotents.** `vagrant provision` peut être relancé sans rien casser : les utilisateurs et les bases déjà présents sont conservés.
- **Code copié dans `/opt/crud-master`** plutôt qu'exécuté depuis `/vagrant`. Le dossier partagé VirtualBox ne gère pas les liens symboliques dont un venv a besoin, et le `venv/` de la machine hôte serait inutilisable dans la VM.
- **Node.js 20 depuis le dépôt NodeSource.** Le Node.js d'Ubuntu 22.04 (v12) est trop ancien pour PM2.
- **Utilisateur RabbitMQ dédié.** L'utilisateur `guest` ne peut se connecter que depuis `localhost`, or la Gateway se connecte depuis une autre VM.
- **Fins de ligne LF forcées** par `.gitattributes`. Un script `.sh` en CRLF échoue sous Linux (`bad interpreter`), et un `.env` en CRLF ajouterait un `\r` invisible à chaque valeur.

---

## Dépannage

| Problème | Solution |
|---|---|
| Postman : `localhost request not supported` | Utiliser **Postman Desktop** (ou le *Desktop Agent*) : la version web passe par les serveurs de Postman |
| Le port 8080 ou 3000 est déjà pris en local | Lancer l'API sur un autre port, par exemple `INVENTORY_APP_PORT=8081 python server.py`, ou arrêter le service qui occupe le port |
| Une API ne répond pas dans une VM | `vagrant ssh <vm>`, puis `sudo pm2 list` et `sudo pm2 logs <app_name>` |
| Code modifié, à redéployer | `vagrant provision <vm>` |
| `vagrant up` échoue sur le réseau privé | Vérifier que l'adaptateur *VirtualBox Host-Only* utilise bien la plage `192.168.56.0/24` |

"""Consumer RabbitMQ : lit billing_queue et enregistre chaque commande en base.

Cycle de vie d'un message :
  1. RabbitMQ nous livre le message (il reste "non acquitté" côté RabbitMQ)
  2. on le décode et on le valide
  3. on l'insère dans la table orders
  4. on envoie un ACK -> RabbitMQ le supprime définitivement de la file

Si le programme plante entre 1 et 4, aucun ACK n'est parti : RabbitMQ
redonnera le message au prochain démarrage. Aucune commande n'est perdue.
"""
import json
import logging
import time
from decimal import Decimal, InvalidOperation

import pika
from pika.exceptions import AMQPConnectionError
from sqlalchemy.exc import SQLAlchemyError

from .config import Config
from .database import SessionLocal
from .models import Order

log = logging.getLogger("billing")

RECONNECT_DELAY = 5  # secondes


class InvalidMessage(Exception):
    """Message impossible à traiter, même en réessayant (mauvais format)."""


def parse_order(body):
    """Transforme le message brut (bytes) en dictionnaire validé.

    Le sujet envoie toutes les valeurs sous forme de texte ("3", "180") :
    on les convertit dans le bon type, et on refuse tout ce qui est incohérent.
    """
    try:
        data = json.loads(body)
    except (json.JSONDecodeError, UnicodeDecodeError) as e:
        raise InvalidMessage(f"JSON invalide : {e}")

    if not isinstance(data, dict):
        raise InvalidMessage("Le message doit être un objet JSON")

    missing = {"user_id", "number_of_items", "total_amount"} - data.keys()
    if missing:
        raise InvalidMessage(f"Champs manquants : {', '.join(sorted(missing))}")

    try:
        order = {
            "user_id": int(data["user_id"]),
            "number_of_items": int(data["number_of_items"]),
            "total_amount": Decimal(str(data["total_amount"])),
        }
    except (ValueError, TypeError, InvalidOperation):
        raise InvalidMessage(f"Valeurs non numériques : {data}")

    if order["user_id"] <= 0 or order["number_of_items"] <= 0 or order["total_amount"] < 0:
        raise InvalidMessage(f"Valeurs hors limites : {data}")
    if not order["total_amount"].is_finite():
        raise InvalidMessage(f"Montant invalide : {data}")

    return order


def on_message(channel, method, properties, body):
    """Appelée par pika pour chaque message reçu."""
    tag = method.delivery_tag

    # 1. Validation : un message mal formé ne sera jamais valide.
    #    On le rejette SANS le remettre dans la file (requeue=False),
    #    sinon il reviendrait en boucle à l'infini.
    try:
        order_data = parse_order(body)
    except InvalidMessage as e:
        log.warning("Message rejeté (%s) : %r", e, body)
        channel.basic_reject(delivery_tag=tag, requeue=False)
        return

    # 2. Insertion en base
    session = SessionLocal()
    try:
        order = Order(**order_data)
        session.add(order)
        session.commit()
        log.info("Commande enregistrée : %r", order)
    except SQLAlchemyError as e:
        # Erreur de base (base arrêtée...) : ce n'est pas la faute du message.
        # On le remet dans la file pour réessayer plus tard.
        session.rollback()
        log.error("Erreur base de données, message remis en file : %s", e)
        time.sleep(RECONNECT_DELAY)
        channel.basic_nack(delivery_tag=tag, requeue=True)
        return
    finally:
        session.close()

    # 3. ACK seulement APRÈS le commit : le message n'est supprimé de la file
    #    que lorsqu'on est sûr que la commande est en base.
    channel.basic_ack(delivery_tag=tag)


def connect():
    """Ouvre une connexion à RabbitMQ et prépare la file."""
    credentials = pika.PlainCredentials(Config.RABBITMQ_USER, Config.RABBITMQ_PASSWORD)
    params = pika.ConnectionParameters(
        host=Config.RABBITMQ_HOST,
        port=Config.RABBITMQ_PORT,
        credentials=credentials,
        heartbeat=60,
    )
    connection = pika.BlockingConnection(params)
    channel = connection.channel()

    # durable=True : la file survit à un redémarrage de RabbitMQ.
    # La Gateway déclarera la file avec EXACTEMENT les mêmes paramètres
    # (sinon RabbitMQ refuse avec une erreur PRECONDITION_FAILED).
    channel.queue_declare(queue=Config.RABBITMQ_QUEUE, durable=True)

    # prefetch_count=1 : RabbitMQ ne nous envoie qu'un message à la fois,
    # le suivant arrive seulement après l'ACK du précédent.
    channel.basic_qos(prefetch_count=1)

    # auto_ack=False (par défaut) : c'est NOUS qui décidons quand acquitter.
    channel.basic_consume(queue=Config.RABBITMQ_QUEUE, on_message_callback=on_message)
    return connection, channel


def run():
    """Boucle principale : consomme, et se reconnecte si RabbitMQ tombe."""
    while True:
        try:
            connection, channel = connect()
            log.info(
                "Connecté à RabbitMQ (%s:%s), en attente sur '%s'...",
                Config.RABBITMQ_HOST, Config.RABBITMQ_PORT, Config.RABBITMQ_QUEUE,
            )
            # Bloque ici : traite d'abord tous les messages déjà en attente,
            # puis chaque nouveau message dès son arrivée.
            channel.start_consuming()
        except AMQPConnectionError as e:
            log.error("RabbitMQ injoignable (%s), nouvel essai dans %ss", e, RECONNECT_DELAY)
            time.sleep(RECONNECT_DELAY)
        except KeyboardInterrupt:
            log.info("Arrêt demandé (Ctrl+C)")
            try:
                connection.close()
            except Exception:
                pass
            break

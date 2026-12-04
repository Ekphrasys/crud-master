"""POST /api/billing : publie le corps de la requête dans RabbitMQ.

La Gateway ne parle JAMAIS directement à la Billing API : elle dépose le
message dans billing_queue et répond tout de suite. Si la Billing API est
arrêtée, le message attend dans la file et sera traité à son redémarrage.
"""
import json
import logging

import pika
from flask import Blueprint, current_app, jsonify, request
from pika.exceptions import AMQPError

billing_bp = Blueprint("billing", __name__)
log = logging.getLogger("gateway")


def publish(message):
    """Ouvre une connexion, publie un message persistant, puis ferme.

    Une connexion par requête : c'est simple et sûr, car une connexion
    pika (BlockingConnection) ne doit pas être partagée entre plusieurs
    threads, et Flask traite les requêtes en parallèle.
    """
    cfg = current_app.config
    params = pika.ConnectionParameters(
        host=cfg["RABBITMQ_HOST"],
        port=cfg["RABBITMQ_PORT"],
        credentials=pika.PlainCredentials(cfg["RABBITMQ_USER"], cfg["RABBITMQ_PASSWORD"]),
        connection_attempts=2,
        retry_delay=1,
    )
    connection = pika.BlockingConnection(params)
    try:
        channel = connection.channel()
        # Mêmes paramètres que la Billing API, sinon PRECONDITION_FAILED
        channel.queue_declare(queue=cfg["RABBITMQ_QUEUE"], durable=True)
        # Publisher confirms : RabbitMQ nous confirme qu'il a bien pris
        # le message en charge avant qu'on réponde "Message posted".
        channel.confirm_delivery()
        channel.basic_publish(
            exchange="",  # exchange par défaut : route vers la file du même nom
            routing_key=cfg["RABBITMQ_QUEUE"],
            body=message,
            properties=pika.BasicProperties(
                content_type="application/json",
                delivery_mode=pika.DeliveryMode.Persistent,  # écrit sur disque
            ),
        )
    finally:
        connection.close()


@billing_bp.route("/api/billing", methods=["POST"], strict_slashes=False)
def post_billing():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return jsonify({"error": "Le corps doit être un objet JSON (Content-Type: application/json)"}), 400

    # Équivalent Python de JSON.stringify(body)
    message = json.dumps(data)

    try:
        publish(message)
    except AMQPError as e:
        log.error("Impossible de publier dans RabbitMQ : %r", e)
        return jsonify({"error": "Service de facturation indisponible"}), 503

    log.info("Message publié dans '%s' : %s", current_app.config["RABBITMQ_QUEUE"], message)
    return jsonify({"message": "Message posted"}), 200

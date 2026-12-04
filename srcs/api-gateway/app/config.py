"""Configuration de l'API Gateway, lue depuis les variables d'environnement.

En local, INVENTORY_APP_HOST et RABBITMQ_HOST valent localhost.
Dans gateway-vm, ils pointeront vers les IP d'inventory-vm et de billing-vm.
"""
import os
from pathlib import Path

from dotenv import load_dotenv

# srcs/api-gateway/app/config.py -> remonter de 3 niveaux = racine du projet
ROOT_ENV = Path(__file__).resolve().parents[3] / ".env"
load_dotenv(ROOT_ENV, override=False)


def _require(name):
    """Récupère une variable obligatoire, ou s'arrête avec un message clair."""
    value = os.getenv(name)
    if value is None:
        raise RuntimeError(f"Variable d'environnement manquante : {name}")
    return value


class Config:
    APP_HOST = os.getenv("GATEWAY_BIND", "0.0.0.0")
    APP_PORT = int(_require("GATEWAY_PORT"))

    INVENTORY_URL = "http://{host}:{port}".format(
        host=_require("INVENTORY_APP_HOST"),
        port=_require("INVENTORY_APP_PORT"),
    )
    INVENTORY_TIMEOUT = 10  # secondes

    RABBITMQ_HOST = _require("RABBITMQ_HOST")
    RABBITMQ_PORT = int(_require("RABBITMQ_PORT"))
    RABBITMQ_USER = _require("RABBITMQ_USER")
    RABBITMQ_PASSWORD = _require("RABBITMQ_PASSWORD")
    RABBITMQ_QUEUE = _require("RABBITMQ_QUEUE")

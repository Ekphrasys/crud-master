"""Configuration de la Billing API, lue depuis les variables d'environnement.

Même principe que l'Inventory API : en local on charge le .env de la racine,
dans les VM les variables sont déjà définies (load_dotenv ne les écrase pas).
"""
import os
from pathlib import Path

from dotenv import load_dotenv

# srcs/billing-app/app/config.py -> remonter de 3 niveaux = racine du projet
ROOT_ENV = Path(__file__).resolve().parents[3] / ".env"
load_dotenv(ROOT_ENV, override=False)


def _require(name):
    """Récupère une variable obligatoire, ou s'arrête avec un message clair."""
    value = os.getenv(name)
    if value is None:
        raise RuntimeError(f"Variable d'environnement manquante : {name}")
    return value


class Config:
    DATABASE_URI = "postgresql://{user}:{password}@{host}:{port}/{name}".format(
        user=_require("BILLING_DB_USER"),
        password=_require("BILLING_DB_PASSWORD"),
        host=_require("BILLING_DB_HOST"),
        port=_require("BILLING_DB_PORT"),
        name=_require("BILLING_DB_NAME"),
    )

    RABBITMQ_HOST = _require("RABBITMQ_HOST")
    RABBITMQ_PORT = int(_require("RABBITMQ_PORT"))
    RABBITMQ_USER = _require("RABBITMQ_USER")
    RABBITMQ_PASSWORD = _require("RABBITMQ_PASSWORD")
    RABBITMQ_QUEUE = _require("RABBITMQ_QUEUE")

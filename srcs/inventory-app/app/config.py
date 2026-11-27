"""Configuration de l'Inventory API, lue depuis les variables d'environnement.

En local, on charge le .env situé à la racine du projet.
Dans les VM, les variables seront déjà définies dans l'environnement
(transmises par Vagrant / PM2) : load_dotenv ne les écrase pas.
"""
import os
from pathlib import Path

from dotenv import load_dotenv

# srcs/inventory-app/app/config.py -> remonter de 3 niveaux = racine du projet
ROOT_ENV = Path(__file__).resolve().parents[3] / ".env"
load_dotenv(ROOT_ENV, override=False)


def _require(name):
    """Récupère une variable obligatoire, ou s'arrête avec un message clair."""
    value = os.getenv(name)
    if value is None:
        raise RuntimeError(f"Variable d'environnement manquante : {name}")
    return value


class Config:
    APP_HOST = os.getenv("INVENTORY_APP_BIND", "0.0.0.0")
    APP_PORT = int(_require("INVENTORY_APP_PORT"))

    SQLALCHEMY_DATABASE_URI = (
        "postgresql://{user}:{password}@{host}:{port}/{name}".format(
            user=_require("INVENTORY_DB_USER"),
            password=_require("INVENTORY_DB_PASSWORD"),
            host=_require("INVENTORY_DB_HOST"),
            port=_require("INVENTORY_DB_PORT"),
            name=_require("INVENTORY_DB_NAME"),
        )
    )
    SQLALCHEMY_TRACK_MODIFICATIONS = False

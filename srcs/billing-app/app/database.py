"""Connexion à PostgreSQL avec SQLAlchemy (sans Flask, cette API n'a pas de routes HTTP)."""
from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, sessionmaker

from .config import Config

# pool_pre_ping : vérifie que la connexion est encore vivante avant de s'en servir
# (utile pour un service qui tourne longtemps et dont la base peut redémarrer)
engine = create_engine(Config.DATABASE_URI, pool_pre_ping=True)

# Fabrique de sessions : on en ouvre une par message traité
SessionLocal = sessionmaker(bind=engine)


class Base(DeclarativeBase):
    """Classe mère de tous les modèles."""


def init_db():
    """Crée les tables si elles n'existent pas encore."""
    from . import models  # noqa: F401  (enregistre Order dans Base.metadata)

    Base.metadata.create_all(engine)

"""Modèle SQLAlchemy : une classe Python = une table PostgreSQL."""
from . import db


class Movie(db.Model):
    __tablename__ = "movies"

    # Clé primaire entière : PostgreSQL l'auto-incrémente (SERIAL / IDENTITY)
    id = db.Column(db.Integer, primary_key=True)
    # Le titre est obligatoire -> NOT NULL en base
    title = db.Column(db.String(255), nullable=False)
    # db.Text = texte sans limite de longueur, facultatif
    description = db.Column(db.Text, nullable=True)

    def to_dict(self):
        """Transforme l'objet en dictionnaire, pour le renvoyer en JSON."""
        return {
            "id": self.id,
            "title": self.title,
            "description": self.description,
        }

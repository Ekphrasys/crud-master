"""Point d'entrée du package : crée et configure l'application Flask."""
from flask import Flask, jsonify
from flask_sqlalchemy import SQLAlchemy
from werkzeug.exceptions import HTTPException

from .config import Config

# L'objet db est créé ici, une seule fois, puis importé par models.py
db = SQLAlchemy()


def create_app():
    app = Flask(__name__)
    app.config.from_object(Config)

    db.init_app(app)

    # Import ici (et pas en haut du fichier) pour éviter les imports circulaires :
    # models.py et routes.py importent eux-mêmes `db` depuis ce fichier.
    from . import models  # noqa: F401
    from .routes import movies_bp

    app.register_blueprint(movies_bp)

    # Erreurs générées par Flask lui-même (URL inconnue, méthode non autorisée...)
    # renvoyées en JSON plutôt qu'en page HTML, pour rester cohérent avec l'API.
    @app.errorhandler(HTTPException)
    def handle_http_error(e):
        return jsonify({"error": e.description}), e.code

    # Crée la table "movies" si elle n'existe pas encore
    with app.app_context():
        db.create_all()

    return app

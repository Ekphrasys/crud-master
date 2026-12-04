"""API Gateway : point d'entrée unique qui route vers les deux services."""
from flask import Flask, jsonify
from werkzeug.exceptions import HTTPException

from .config import Config


def create_app():
    app = Flask(__name__)
    app.config.from_object(Config)

    from .billing import billing_bp
    from .movies_proxy import movies_bp

    app.register_blueprint(movies_bp)
    app.register_blueprint(billing_bp)

    # Erreurs générées par la Gateway elle-même (route inconnue...) en JSON
    @app.errorhandler(HTTPException)
    def handle_http_error(e):
        return jsonify({"error": e.description}), e.code

    return app

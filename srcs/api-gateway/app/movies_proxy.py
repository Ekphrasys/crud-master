"""Proxy HTTP : /api/movies/* est transmis tel quel à l'Inventory API.

Le sujet demande de ne PAS vérifier le contenu : la Gateway relaie la
requête (méthode, chemin, paramètres, corps) et renvoie EXACTEMENT la
réponse reçue (code HTTP, corps, Content-Type).
"""
import logging

import requests
from flask import Blueprint, Response, current_app, jsonify, request

movies_bp = Blueprint("movies_proxy", __name__)
log = logging.getLogger("gateway")

METHODS = ["GET", "POST", "PUT", "DELETE"]


# strict_slashes=False : /api/movies/ (avec slash, comme dans l'audit) est aussi acceptée
@movies_bp.route("/api/movies", methods=METHODS, strict_slashes=False)
@movies_bp.route("/api/movies/<path:subpath>", methods=METHODS)
def proxy_movies(subpath=None):
    # On reconstruit la même URL côté Inventory API.
    # request.full_path garde aussi les paramètres (?title=...).
    target = current_app.config["INVENTORY_URL"] + request.full_path.rstrip("?")

    # On ne transmet que le Content-Type : les autres en-têtes (Host,
    # Content-Length...) sont propres à la connexion et requests les recalcule.
    headers = {}
    if request.content_type:
        headers["Content-Type"] = request.content_type

    try:
        upstream = requests.request(
            method=request.method,
            url=target,
            headers=headers,
            data=request.get_data(),  # corps brut, sans le décoder
            timeout=current_app.config["INVENTORY_TIMEOUT"],
        )
    except requests.exceptions.RequestException as e:
        # L'Inventory API est arrêtée ou injoignable
        log.error("Inventory API injoignable (%s) : %s", target, e)
        return jsonify({"error": "Inventory API indisponible"}), 502

    return Response(
        upstream.content,
        status=upstream.status_code,
        content_type=upstream.headers.get("Content-Type"),
    )

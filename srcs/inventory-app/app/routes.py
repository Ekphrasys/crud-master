"""Routes CRUD de l'Inventory API."""
from flask import Blueprint, jsonify, request

from . import db
from .models import Movie

movies_bp = Blueprint("movies", __name__, url_prefix="/api/movies")


# ---------- Fonctions utilitaires ----------

def error(message, status):
    """Réponse d'erreur au format JSON, toujours la même forme."""
    return jsonify({"error": message}), status


def get_json_body():
    """Renvoie le corps JSON de la requête, ou None s'il est absent/invalide.

    silent=True : au lieu de lever une exception si le JSON est mal formé
    ou si le Content-Type n'est pas application/json, Flask renvoie None.
    """
    data = request.get_json(silent=True)
    return data if isinstance(data, dict) else None


def validate_fields(data, partial=False):
    """Vérifie title/description. Renvoie un message d'erreur ou None.

    partial=False (POST) : title est obligatoire.
    partial=True  (PUT)  : chaque champ est facultatif, mais s'il est
                           présent il doit être valide.
    """
    if "title" in data or not partial:
        title = data.get("title")
        if not isinstance(title, str) or not title.strip():
            return "Le champ 'title' est obligatoire et doit être un texte non vide"
    if "description" in data:
        description = data["description"]
        if description is not None and not isinstance(description, str):
            return "Le champ 'description' doit être un texte"
    return None


def find_movie_or_404(movie_id):
    """Renvoie (film, None) si trouvé, sinon (None, réponse 404)."""
    movie = db.session.get(Movie, movie_id)
    if movie is None:
        return None, error(f"Film {movie_id} introuvable", 404)
    return movie, None


# ---------- /api/movies ----------

# strict_slashes=False : /api/movies et /api/movies/ sont acceptées toutes les deux
@movies_bp.route("", methods=["GET"], strict_slashes=False)
def get_movies():
    """GET /api/movies et GET /api/movies?title=xxx"""
    title = request.args.get("title")
    query = Movie.query
    if title:
        # ilike = recherche insensible à la casse, % = "n'importe quoi"
        query = query.filter(Movie.title.ilike(f"%{title}%"))
    movies = query.order_by(Movie.id).all()
    return jsonify([movie.to_dict() for movie in movies]), 200


@movies_bp.route("", methods=["POST"], strict_slashes=False)
def create_movie():
    """POST /api/movies : crée un film."""
    data = get_json_body()
    if data is None:
        return error("Le corps de la requête doit être un objet JSON", 400)

    message = validate_fields(data)
    if message:
        return error(message, 400)

    movie = Movie(title=data["title"].strip(), description=data.get("description"))
    db.session.add(movie)
    db.session.commit()  # c'est le commit qui génère l'id
    # 200 et non 201 Created : c'est le code attendu par la grille d'audit
    return jsonify(movie.to_dict()), 200


@movies_bp.route("", methods=["DELETE"], strict_slashes=False)
def delete_all_movies():
    """DELETE /api/movies : supprime tous les films."""
    deleted = Movie.query.delete()  # renvoie le nombre de lignes supprimées
    db.session.commit()
    return jsonify({"message": f"{deleted} film(s) supprimé(s)"}), 200


# ---------- /api/movies/<id> ----------
# <int:movie_id> : Flask n'accepte que des entiers ; /api/movies/abc -> 404 automatique

@movies_bp.route("/<int:movie_id>", methods=["GET"])
def get_movie(movie_id):
    """GET /api/movies/:id"""
    movie, not_found = find_movie_or_404(movie_id)
    if not_found:
        return not_found
    return jsonify(movie.to_dict()), 200


@movies_bp.route("/<int:movie_id>", methods=["PUT"])
def update_movie(movie_id):
    """PUT /api/movies/:id : met à jour les champs fournis."""
    movie, not_found = find_movie_or_404(movie_id)
    if not_found:
        return not_found

    data = get_json_body()
    if data is None:
        return error("Le corps de la requête doit être un objet JSON", 400)

    message = validate_fields(data, partial=True)
    if message:
        return error(message, 400)

    if "title" in data:
        movie.title = data["title"].strip()
    if "description" in data:
        movie.description = data["description"]
    # Pas besoin de db.session.add : l'objet est déjà suivi par la session
    db.session.commit()
    return jsonify(movie.to_dict()), 200


@movies_bp.route("/<int:movie_id>", methods=["DELETE"])
def delete_movie(movie_id):
    """DELETE /api/movies/:id"""
    movie, not_found = find_movie_or_404(movie_id)
    if not_found:
        return not_found
    db.session.delete(movie)
    db.session.commit()
    return jsonify({"message": f"Film {movie_id} supprimé"}), 200

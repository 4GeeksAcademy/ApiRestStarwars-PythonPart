"""
This module takes care of starting the API Server, Loading the DB and Adding the endpoints
"""
import os
from flask import Flask, request, jsonify, url_for
from flask_migrate import Migrate
from flask_swagger import swagger
from flask_cors import CORS
from utils import APIException, generate_sitemap
from admin import setup_admin
from models import db, User, People, Planet, Favorite

app = Flask(__name__)
app.url_map.strict_slashes = False

db_url = os.getenv("DATABASE_URL")
if db_url is not None:
    app.config['SQLALCHEMY_DATABASE_URI'] = db_url.replace("postgres://", "postgresql://")
else:
    app.config['SQLALCHEMY_DATABASE_URI'] = "sqlite:////tmp/test.db"
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

MIGRATE = Migrate(app, db)
db.init_app(app)
CORS(app)
setup_admin(app)


@app.errorhandler(APIException)
def handle_invalid_usage(error):
    return jsonify(error.to_dict()), error.status_code

@app.route('/')
def sitemap():
    return generate_sitemap(app)


# ─── PERSONAS ──────────────────────────────────────────────────────────────────

@app.route('/people', methods=['GET'])
def get_people():
    people = People.query.all()
    return jsonify([p.serialize() for p in people]), 200


@app.route('/people/<int:people_id>', methods=['GET'])
def get_person(people_id):
    person = People.query.get(people_id)
    if person is None:
        raise APIException("Person not found", status_code=404)
    return jsonify(person.serialize()), 200


# ─── PLANETAS ─────────────────────────────────────────────────────────────────

@app.route('/planets', methods=['GET'])
def get_planets():
    planets = Planet.query.all()
    return jsonify([p.serialize() for p in planets]), 200


@app.route('/planets/<int:planet_id>', methods=['GET'])
def get_planet(planet_id):
    planet = Planet.query.get(planet_id)
    if planet is None:
        raise APIException("Planet not found", status_code=404)
    return jsonify(planet.serialize()), 200


# ─── USUARIOS ───────────────────────────────────────────────────────────────────

@app.route('/users', methods=['GET'])
def get_users():
    users = User.query.all()
    return jsonify([u.serialize() for u in users]), 200


# NOTE: Sin auth, el usuario actual se indica con ?user_id=<id>

def get_current_user():
    user_id = request.args.get("user_id")
    if not user_id:
        raise APIException("user_id is required (no auth system yet)", status_code=400)
    user = User.query.get(int(user_id))
    if user is None:
        raise APIException("User not found", status_code=404)
    return user


@app.route('/users/favorites', methods=['GET'])
def get_user_favorites():
    user = get_current_user()
    return jsonify([f.serialize() for f in user.favorites]), 200


@app.route('/favorite/planet/<int:planet_id>', methods=['POST'])
def add_favorite_planet(planet_id):
    user = get_current_user()
    planet = Planet.query.get(planet_id)
    if planet is None:
        raise APIException("Planet not found", status_code=404)
    existing = Favorite.query.filter_by(user_id=user.id, planet_id=planet_id).first()
    if existing:
        raise APIException("Planet already in favorites", status_code=400)
    fav = Favorite(user_id=user.id, planet_id=planet_id)
    db.session.add(fav)
    db.session.commit()
    return jsonify(fav.serialize()), 201


@app.route('/favorite/people/<int:people_id>', methods=['POST'])
def add_favorite_people(people_id):
    user = get_current_user()
    person = People.query.get(people_id)
    if person is None:
        raise APIException("Person not found", status_code=404)
    existing = Favorite.query.filter_by(user_id=user.id, people_id=people_id).first()
    if existing:
        raise APIException("Person already in favorites", status_code=400)
    fav = Favorite(user_id=user.id, people_id=people_id)
    db.session.add(fav)
    db.session.commit()
    return jsonify(fav.serialize()), 201


@app.route('/favorite/planet/<int:planet_id>', methods=['DELETE'])
def delete_favorite_planet(planet_id):
    user = get_current_user()
    fav = Favorite.query.filter_by(user_id=user.id, planet_id=planet_id).first()
    if fav is None:
        raise APIException("Favorite planet not found", status_code=404)
    db.session.delete(fav)
    db.session.commit()
    return jsonify({"msg": "Favorite planet deleted"}), 200


@app.route('/favorite/people/<int:people_id>', methods=['DELETE'])
def delete_favorite_people(people_id):
    user = get_current_user()
    fav = Favorite.query.filter_by(user_id=user.id, people_id=people_id).first()
    if fav is None:
        raise APIException("Favorite person not found", status_code=404)
    db.session.delete(fav)
    db.session.commit()
    return jsonify({"msg": "Favorite person deleted"}), 200

if __name__ == '__main__':
    PORT = int(os.environ.get('PORT', 3000))
    app.run(host='0.0.0.0', port=PORT, debug=False)

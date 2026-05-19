from flask import Blueprint, jsonify, request
from flask_jwt_extended import create_access_token

from ..models import User

auth_bp = Blueprint("auth", __name__)


@auth_bp.post("/login")
def login():
    data = request.get_json(silent=True) or {}
    email = (data.get("email") or "").strip().lower()
    password = data.get("password") or ""

    if not email or not password:
        return jsonify(error="bad_request", message="email and password required"), 400

    user = User.query.filter_by(email=email).first()
    if user is None or not user.check_password(password):
        return jsonify(error="invalid_credentials"), 401

    token = create_access_token(identity=str(user.id))
    return jsonify(
        access_token=token,
        user={"id": user.id, "email": user.email, "role": user.role, "name": user.name},
    )

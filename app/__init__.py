from flask import Flask, jsonify

from .extensions import db, migrate, jwt
from config import Config


def create_app(config_class: type = Config) -> Flask:
    app = Flask(__name__)
    app.config.from_object(config_class)

    db.init_app(app)
    migrate.init_app(app, db)
    jwt.init_app(app)

    from . import models  # noqa: F401  (register models with SQLAlchemy)

    from .auth.routes import auth_bp
    from .learner.routes import learner_bp
    from .teacher.routes import teacher_bp
    from .activities.routes import activities_bp

    app.register_blueprint(auth_bp, url_prefix="/auth")
    app.register_blueprint(learner_bp, url_prefix="/learner")
    app.register_blueprint(teacher_bp, url_prefix="/teacher")
    app.register_blueprint(activities_bp, url_prefix="/activities")

    @app.get("/health")
    def health():
        return jsonify(status="ok")

    register_error_handlers(app)
    register_jwt_handlers(app)
    return app


def register_error_handlers(app: Flask) -> None:
    @app.errorhandler(404)
    def not_found(_):
        return jsonify(error="not_found"), 404

    @app.errorhandler(400)
    def bad_request(err):
        return jsonify(error="bad_request", message=str(err.description)), 400

    @app.errorhandler(403)
    def forbidden(_):
        return jsonify(error="forbidden"), 403


def register_jwt_handlers(app: Flask) -> None:
    @jwt.unauthorized_loader
    def _missing_token(reason):
        return jsonify(error="unauthorized", message=reason), 401

    @jwt.invalid_token_loader
    def _invalid_token(reason):
        return jsonify(error="invalid_token", message=reason), 401

    @jwt.expired_token_loader
    def _expired_token(_jwt_header, _jwt_payload):
        return jsonify(error="token_expired"), 401

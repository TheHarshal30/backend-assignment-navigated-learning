from functools import wraps
from typing import Iterable

from flask import abort, g
from flask_jwt_extended import get_jwt_identity, verify_jwt_in_request

from ..extensions import db
from ..models import User, ROLE_TEACHER


def _load_current_user() -> User:
    verify_jwt_in_request()
    user_id = get_jwt_identity()
    user = db.session.get(User, int(user_id))
    if user is None:
        abort(401)
    g.current_user = user
    return user


def role_required(*roles: str):
    """Require the authenticated user to have one of the listed roles."""
    allowed = set(roles)

    def decorator(fn):
        @wraps(fn)
        def wrapper(*args, **kwargs):
            user = _load_current_user()
            if user.role not in allowed:
                abort(403)
            return fn(*args, **kwargs)

        return wrapper

    return decorator


def learner_self_or_teacher(param_name: str = "learner_id"):
    """Allow access if the caller is the learner identified in the URL, or any teacher."""

    def decorator(fn):
        @wraps(fn)
        def wrapper(*args, **kwargs):
            user = _load_current_user()
            target_id = int(kwargs.get(param_name))
            if user.role == ROLE_TEACHER:
                return fn(*args, **kwargs)
            if user.id != target_id:
                abort(403)
            return fn(*args, **kwargs)

        return wrapper

    return decorator


def auth_required(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        _load_current_user()
        return fn(*args, **kwargs)

    return wrapper


def current_user_roles() -> Iterable[str]:
    user = getattr(g, "current_user", None)
    return [user.role] if user else []

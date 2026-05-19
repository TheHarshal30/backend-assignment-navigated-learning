from flask import Blueprint, g, jsonify, request

from ..auth.decorators import auth_required
from ..extensions import db
from ..models import (
    ACTIVITY_TYPES,
    ActivityLog,
    ROLE_LEARNER,
    ROLE_TEACHER,
    Topic,
)

activities_bp = Blueprint("activities", __name__)


@activities_bp.post("/log")
@auth_required
def log_activity():
    data = request.get_json(silent=True) or {}
    user = g.current_user

    activity_type = data.get("activity_type")
    topic_external_id = data.get("topic_id")
    learner_id_override = data.get("learner_id")

    if activity_type not in ACTIVITY_TYPES:
        return (
            jsonify(error="bad_request", message=f"activity_type must be one of {list(ACTIVITY_TYPES)}"),
            400,
        )

    if user.role == ROLE_LEARNER:
        learner_id = user.id
    elif user.role == ROLE_TEACHER:
        if learner_id_override is None:
            return jsonify(error="bad_request", message="learner_id required when teacher logs"), 400
        learner_id = int(learner_id_override)
    else:
        return jsonify(error="forbidden"), 403

    topic_id = None
    if topic_external_id is not None:
        topic = Topic.query.filter_by(external_id=topic_external_id).first()
        if topic is None:
            return jsonify(error="not_found", message="topic not found"), 404
        topic_id = topic.id

    log = ActivityLog(
        learner_id=learner_id, topic_id=topic_id, activity_type=activity_type
    )
    db.session.add(log)
    db.session.commit()

    return (
        jsonify(
            id=log.id,
            learner_id=learner_id,
            topic_id=topic_external_id,
            activity_type=activity_type,
            timestamp=log.timestamp.isoformat() + "Z",
        ),
        201,
    )

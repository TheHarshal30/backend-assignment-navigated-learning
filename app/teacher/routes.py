from decimal import Decimal, InvalidOperation

from flask import Blueprint, jsonify, request

from ..auth.decorators import role_required
from ..extensions import db
from ..models import (
    LearnerProficiency,
    ROLE_LEARNER,
    ROLE_TEACHER,
    Topic,
    User,
)

teacher_bp = Blueprint("teacher", __name__)


@teacher_bp.get("/learners")
@role_required(ROLE_TEACHER)
def list_learners():
    learners = User.query.filter_by(role=ROLE_LEARNER).order_by(User.id.asc()).all()
    return jsonify(
        learners=[
            {"id": u.id, "email": u.email, "name": u.name} for u in learners
        ]
    )


@teacher_bp.put("/proficiency")
@role_required(ROLE_TEACHER)
def update_proficiency():
    data = request.get_json(silent=True) or {}
    learner_id = data.get("learner_id")
    topic_external_id = data.get("topic_id")
    raw_value = data.get("proficiency")

    if learner_id is None or topic_external_id is None or raw_value is None:
        return (
            jsonify(error="bad_request", message="learner_id, topic_id, proficiency required"),
            400,
        )

    learner = db.session.get(User, learner_id)
    if learner is None or learner.role != ROLE_LEARNER:
        return jsonify(error="not_found", message="learner not found"), 404

    topic = Topic.query.filter_by(external_id=topic_external_id).first()
    if topic is None:
        return jsonify(error="not_found", message="topic not found"), 404

    try:
        value = Decimal(str(raw_value))
    except InvalidOperation:
        return jsonify(error="bad_request", message="proficiency must be a number"), 400
    if value < 0 or value > 1:
        return jsonify(error="bad_request", message="proficiency must be in [0, 1]"), 400

    row = LearnerProficiency.query.filter_by(
        learner_id=learner.id, topic_id=topic.id
    ).first()
    if row is None:
        row = LearnerProficiency(learner_id=learner.id, topic_id=topic.id, proficiency=value)
        db.session.add(row)
    else:
        row.proficiency = value
    db.session.commit()

    return jsonify(
        learner_id=learner.id,
        topic_id=topic.external_id,
        proficiency=float(row.proficiency),
    )

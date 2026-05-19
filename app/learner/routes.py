from flask import Blueprint, abort, jsonify

from ..auth.decorators import learner_self_or_teacher
from ..extensions import db
from ..models import (
    Prerequisite,
    ROLE_LEARNER,
    Topic,
    User,
)
from ..utils.diversity import activity_counts, diversity_summary
from ..utils.prerequisites import proficiency_map
from ..utils.recommendations import recommend_topics

learner_bp = Blueprint("learner", __name__)


def _get_learner_or_404(learner_id: int) -> User:
    user = db.session.get(User, learner_id)
    if user is None or user.role != ROLE_LEARNER:
        abort(404)
    return user


@learner_bp.get("/<int:learner_id>/map")
@learner_self_or_teacher("learner_id")
def get_map(learner_id: int):
    _get_learner_or_404(learner_id)
    profs = proficiency_map(learner_id)

    topics = Topic.query.order_by(Topic.id.asc()).all()
    topic_payload = [
        {
            "id": t.external_id,
            "name": t.name,
            "proficiency": round(profs.get(t.id, 0.0), 2),
        }
        for t in topics
    ]

    id_to_external = {t.id: t.external_id for t in topics}
    edges = Prerequisite.query.all()
    edge_payload = [
        {
            "from": id_to_external[e.prereq_topic_id],
            "to": id_to_external[e.topic_id],
        }
        for e in edges
        if e.prereq_topic_id in id_to_external and e.topic_id in id_to_external
    ]

    return jsonify(learner_id=learner_id, topics=topic_payload, edges=edge_payload)


@learner_bp.get("/<int:learner_id>/activities")
@learner_self_or_teacher("learner_id")
def get_activities(learner_id: int):
    _get_learner_or_404(learner_id)
    counts = activity_counts(learner_id)
    summary = diversity_summary(counts)
    return jsonify(learner_id=learner_id, activities=counts, diversity=summary)


@learner_bp.get("/<int:learner_id>/recommendations")
@learner_self_or_teacher("learner_id")
def get_recommendations(learner_id: int):
    _get_learner_or_404(learner_id)
    recs = recommend_topics(learner_id)
    return jsonify(
        learner_id=learner_id,
        recommendations=[r.to_json() for r in recs],
    )

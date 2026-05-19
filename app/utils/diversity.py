from typing import Dict

from flask import current_app
from sqlalchemy import func

from ..extensions import db
from ..models import ACTIVITY_TYPES, ActivityLog


def activity_counts(learner_id: int) -> Dict[str, int]:
    rows = (
        db.session.query(ActivityLog.activity_type, func.count(ActivityLog.id))
        .filter(ActivityLog.learner_id == learner_id)
        .group_by(ActivityLog.activity_type)
        .all()
    )
    counts = {t: 0 for t in ACTIVITY_TYPES}
    for t, c in rows:
        counts[t] = int(c)
    return counts


def diversity_summary(counts: Dict[str, int]) -> dict:
    total = sum(counts.values())
    dominance_threshold = current_app.config["DIVERSITY_DOMINANCE_THRESHOLD"]

    if total == 0:
        return {
            "total": 0,
            "low_diversity": False,
            "dominant_activity": None,
            "dominant_share": 0.0,
        }

    dominant_type = max(counts, key=counts.get)
    share = counts[dominant_type] / total
    return {
        "total": total,
        "low_diversity": share > dominance_threshold,
        "dominant_activity": dominant_type,
        "dominant_share": round(share, 3),
    }

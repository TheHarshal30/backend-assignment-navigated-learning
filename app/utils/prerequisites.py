from dataclasses import dataclass
from typing import Dict, List

from flask import current_app

from ..models import Prerequisite, Topic


@dataclass
class PrereqStatus:
    topic: Topic
    proficiency: float
    met: bool


def proficiency_map(learner_id: int) -> Dict[int, float]:
    from ..models import LearnerProficiency

    rows = LearnerProficiency.query.filter_by(learner_id=learner_id).all()
    return {r.topic_id: float(r.proficiency) for r in rows}


def prerequisite_status(
    topic_id: int, proficiencies: Dict[int, float]
) -> List[PrereqStatus]:
    threshold = current_app.config["PROFICIENCY_THRESHOLD"]
    edges = Prerequisite.query.filter_by(topic_id=topic_id).all()
    result = []
    for edge in edges:
        prof = proficiencies.get(edge.prereq_topic_id, 0.0)
        result.append(
            PrereqStatus(topic=edge.prereq, proficiency=prof, met=prof >= threshold)
        )
    return result


def prerequisites_met(topic_id: int, proficiencies: Dict[int, float]) -> bool:
    return all(s.met for s in prerequisite_status(topic_id, proficiencies))

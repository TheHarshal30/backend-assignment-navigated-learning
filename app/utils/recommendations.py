from dataclasses import dataclass
from typing import List

from flask import current_app

from ..models import Topic
from .prerequisites import (
    PrereqStatus,
    prerequisite_status,
    proficiency_map,
)


@dataclass
class Recommendation:
    topic: Topic
    reason: str
    category: str  # "ready", "strengthen_prereq", "fallback"

    def to_json(self) -> dict:
        return {
            "topic": self.topic.name,
            "topic_id": self.topic.external_id,
            "reason": self.reason,
            "category": self.category,
        }


def _format_missing(missing: List[PrereqStatus], threshold: float) -> str:
    parts = [f"{m.topic.name} ({m.proficiency:.2f}/{threshold:.2f})" for m in missing]
    return ", ".join(parts)


def recommend_topics(learner_id: int, limit: int = 5) -> List[Recommendation]:
    threshold = current_app.config["PROFICIENCY_THRESHOLD"]
    proficiencies = proficiency_map(learner_id)

    ready: List[Recommendation] = []
    strengthen: List[Recommendation] = []
    fallback: List[Recommendation] = []

    topics = Topic.query.order_by(Topic.id.asc()).all()

    for topic in topics:
        current_prof = proficiencies.get(topic.id, 0.0)
        if current_prof >= threshold:
            continue  # already mastered

        prereqs = prerequisite_status(topic.id, proficiencies)
        missing = [p for p in prereqs if not p.met]

        if not missing:
            ready.append(
                Recommendation(
                    topic=topic,
                    reason=(
                        f"All prerequisites met; current proficiency {current_prof:.2f} "
                        f"is below mastery threshold {threshold:.2f}."
                    )
                    if prereqs
                    else (
                        f"Foundational topic; current proficiency {current_prof:.2f} "
                        f"is below mastery threshold {threshold:.2f}."
                    ),
                    category="ready",
                )
            )
            continue

        # If any missing prereq is in the "partially learned" band, suggest strengthening it.
        partial = [m for m in missing if 0.3 <= m.proficiency < threshold]
        if partial:
            # Recommend the partial prereq, not the gated topic itself.
            for p in partial:
                strengthen.append(
                    Recommendation(
                        topic=p.topic,
                        reason=(
                            f"Strengthen this to unlock '{topic.name}'. "
                            f"Current proficiency {p.proficiency:.2f} is below "
                            f"threshold {threshold:.2f}."
                        ),
                        category="strengthen_prereq",
                    )
                )
            continue

        # Otherwise fall back: surface the gated topic with explanation.
        fallback.append(
            Recommendation(
                topic=topic,
                reason=(
                    f"Missing prerequisite(s): "
                    f"{_format_missing(missing, threshold)}."
                ),
                category="fallback",
            )
        )

    # Priority: ready -> strengthen -> fallback (lowest proficiency first within fallback).
    # Dedupe globally so a topic that is both directly recommendable and a
    # partial prereq for another topic shows up once, under the strongest
    # category (ready > strengthen_prereq > fallback).
    fallback.sort(key=lambda r: proficiencies.get(r.topic.id, 0.0))
    ordered = _dedupe(ready + strengthen + fallback)
    return ordered[:limit]


def _dedupe(recs: List[Recommendation]) -> List[Recommendation]:
    seen: set = set()
    out: List[Recommendation] = []
    for r in recs:
        if r.topic.id in seen:
            continue
        seen.add(r.topic.id)
        out.append(r)
    return out

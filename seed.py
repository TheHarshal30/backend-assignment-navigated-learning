"""Populate the database with mock data for development.

Idempotent: safe to run repeatedly. Existing rows (matched by natural keys)
are updated in-place rather than duplicated.

Usage:
    python seed.py
"""
from decimal import Decimal

from app import create_app
from app.extensions import db
from app.models import (
    ActivityLog,
    LearnerProficiency,
    LearningPath,
    LearningPathNode,
    Prerequisite,
    ROLE_LEARNER,
    ROLE_TEACHER,
    Topic,
    User,
)


TOPICS = [
    ("T1", "Linear Algebra", "Vectors, matrices, eigenvalues."),
    ("T2", "Probability", "Distributions, expectation, Bayes."),
    ("T3", "Neural Networks", "Perceptrons, backprop, deep nets."),
]

PREREQS = [
    ("T2", "T1"),  # Probability depends on Linear Algebra
    ("T3", "T2"),  # Neural Networks depends on Probability
]

USERS = [
    {"email": "teacher@example.com", "password": "teacher123", "role": ROLE_TEACHER, "name": "Tara Teacher"},
    {"email": "learner1@example.com", "password": "learner123", "role": ROLE_LEARNER, "name": "Lana Learner"},
    {"email": "learner2@example.com", "password": "learner123", "role": ROLE_LEARNER, "name": "Leo Learner"},
]

# learner email -> {topic external_id: proficiency}
PROFICIENCIES = {
    "learner1@example.com": {"T1": Decimal("0.70"), "T2": Decimal("0.40")},
    "learner2@example.com": {"T1": Decimal("0.20")},
}

# learner email -> list of (activity_type, topic external_id or None)
ACTIVITIES = {
    "learner1@example.com": [
        ("reading", "T1"),
        ("reading", "T1"),
        ("coding", "T1"),
        ("quiz", "T1"),
        ("reading", "T2"),
        ("discussion", "T2"),
        ("reading", "T2"),
    ],
    "learner2@example.com": [
        ("reading", "T1"),
        ("reading", "T1"),
        ("reading", "T1"),
    ],
}


def upsert_topics():
    for ext, name, desc in TOPICS:
        t = Topic.query.filter_by(external_id=ext).first()
        if t is None:
            db.session.add(Topic(external_id=ext, name=name, description=desc))
        else:
            t.name, t.description = name, desc
    db.session.flush()


def upsert_prereqs():
    Prerequisite.query.delete()
    for topic_ext, prereq_ext in PREREQS:
        topic = Topic.query.filter_by(external_id=topic_ext).one()
        prereq = Topic.query.filter_by(external_id=prereq_ext).one()
        db.session.add(
            Prerequisite(topic_id=topic.id, prereq_topic_id=prereq.id)
        )
    db.session.flush()


def upsert_users():
    for spec in USERS:
        u = User.query.filter_by(email=spec["email"]).first()
        if u is None:
            u = User(email=spec["email"], role=spec["role"], name=spec["name"])
            u.set_password(spec["password"])
            db.session.add(u)
        else:
            u.role = spec["role"]
            u.name = spec["name"]
            u.set_password(spec["password"])
    db.session.flush()


def upsert_learning_paths():
    LearningPathNode.query.delete()
    LearningPath.query.delete()
    db.session.flush()

    path = LearningPath(name="ML Fundamentals", description="Foundations for ML.")
    db.session.add(path)
    db.session.flush()

    for step, ext in enumerate(["T1", "T2", "T3"], start=1):
        topic = Topic.query.filter_by(external_id=ext).one()
        db.session.add(
            LearningPathNode(path_id=path.id, topic_id=topic.id, step_order=step)
        )
    db.session.flush()


def upsert_proficiencies():
    LearnerProficiency.query.delete()
    for email, items in PROFICIENCIES.items():
        learner = User.query.filter_by(email=email).one()
        for ext, value in items.items():
            topic = Topic.query.filter_by(external_id=ext).one()
            db.session.add(
                LearnerProficiency(
                    learner_id=learner.id, topic_id=topic.id, proficiency=value
                )
            )
    db.session.flush()


def upsert_activities():
    ActivityLog.query.delete()
    for email, items in ACTIVITIES.items():
        learner = User.query.filter_by(email=email).one()
        for activity_type, ext in items:
            topic_id = None
            if ext is not None:
                topic_id = Topic.query.filter_by(external_id=ext).one().id
            db.session.add(
                ActivityLog(
                    learner_id=learner.id,
                    topic_id=topic_id,
                    activity_type=activity_type,
                )
            )
    db.session.flush()


def main():
    app = create_app()
    with app.app_context():
        upsert_topics()
        upsert_users()
        upsert_prereqs()
        upsert_learning_paths()
        upsert_proficiencies()
        upsert_activities()
        db.session.commit()
        print("Seed complete.")


if __name__ == "__main__":
    main()

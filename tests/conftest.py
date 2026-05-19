"""Test fixtures.

Tests run against a fresh in-memory SQLite DB per test. The production target
is MySQL; SQLAlchemy's Enum + CheckConstraint are portable enough that the
schema works on both.
"""
from decimal import Decimal

import pytest
from flask_jwt_extended import create_access_token

from app import create_app
from app.extensions import db
from app.models import (
    ActivityLog,
    LearnerProficiency,
    Prerequisite,
    ROLE_LEARNER,
    ROLE_TEACHER,
    Topic,
    User,
)


class TestConfig:
    SQLALCHEMY_DATABASE_URI = "sqlite:///:memory:"
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    SQLALCHEMY_ENGINE_OPTIONS = {}
    JWT_SECRET_KEY = "test-secret-key-that-is-at-least-32-bytes-long"
    PROFICIENCY_THRESHOLD = 0.7
    DIVERSITY_DOMINANCE_THRESHOLD = 0.7
    TESTING = True


@pytest.fixture()
def app():
    app = create_app(TestConfig)
    with app.app_context():
        db.create_all()
        yield app
        db.session.remove()
        db.drop_all()


@pytest.fixture()
def client(app):
    return app.test_client()


@pytest.fixture()
def topics(app):
    """Seed T1 -> T2 -> T3 with prereq edges T2->T1, T3->T2."""
    t1 = Topic(external_id="T1", name="Linear Algebra")
    t2 = Topic(external_id="T2", name="Probability")
    t3 = Topic(external_id="T3", name="Neural Networks")
    db.session.add_all([t1, t2, t3])
    db.session.flush()
    db.session.add_all(
        [
            Prerequisite(topic_id=t2.id, prereq_topic_id=t1.id),
            Prerequisite(topic_id=t3.id, prereq_topic_id=t2.id),
        ]
    )
    db.session.commit()
    return {"T1": t1, "T2": t2, "T3": t3}


@pytest.fixture()
def users(app):
    teacher = User(email="teacher@x.com", role=ROLE_TEACHER, name="T")
    teacher.set_password("pw")
    learner1 = User(email="l1@x.com", role=ROLE_LEARNER, name="L1")
    learner1.set_password("pw")
    learner2 = User(email="l2@x.com", role=ROLE_LEARNER, name="L2")
    learner2.set_password("pw")
    db.session.add_all([teacher, learner1, learner2])
    db.session.commit()
    return {"teacher": teacher, "learner1": learner1, "learner2": learner2}


@pytest.fixture()
def token_for(app):
    def _make(user):
        with app.app_context():
            return create_access_token(identity=str(user.id))

    return _make


def set_proficiency(learner, topic, value):
    db.session.add(
        LearnerProficiency(
            learner_id=learner.id, topic_id=topic.id, proficiency=Decimal(str(value))
        )
    )
    db.session.commit()


def add_activity(learner, topic, activity_type):
    db.session.add(
        ActivityLog(
            learner_id=learner.id,
            topic_id=topic.id if topic is not None else None,
            activity_type=activity_type,
        )
    )
    db.session.commit()

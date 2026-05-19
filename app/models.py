from datetime import datetime
from decimal import Decimal

from sqlalchemy import CheckConstraint
from werkzeug.security import check_password_hash, generate_password_hash

from .extensions import db


ROLE_LEARNER = "learner"
ROLE_TEACHER = "teacher"

ACTIVITY_TYPES = ("reading", "coding", "discussion", "quiz")


class User(db.Model):
    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True)
    email = db.Column(db.String(255), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    role = db.Column(db.Enum(ROLE_LEARNER, ROLE_TEACHER, name="user_role"), nullable=False)
    name = db.Column(db.String(100))
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)

    proficiencies = db.relationship(
        "LearnerProficiency", backref="learner", cascade="all, delete-orphan"
    )
    activities = db.relationship(
        "ActivityLog", backref="learner", cascade="all, delete-orphan"
    )

    def set_password(self, raw: str) -> None:
        self.password_hash = generate_password_hash(raw, method="pbkdf2:sha256")

    def check_password(self, raw: str) -> bool:
        return check_password_hash(self.password_hash, raw)


class Topic(db.Model):
    __tablename__ = "topics"

    id = db.Column(db.Integer, primary_key=True)
    external_id = db.Column(db.String(50), unique=True, nullable=False)
    name = db.Column(db.String(255), nullable=False)
    description = db.Column(db.Text)

    prereq_edges = db.relationship(
        "Prerequisite",
        foreign_keys="Prerequisite.topic_id",
        backref="topic",
        cascade="all, delete-orphan",
    )


class Prerequisite(db.Model):
    __tablename__ = "prerequisites"

    topic_id = db.Column(
        db.Integer, db.ForeignKey("topics.id", ondelete="CASCADE"), primary_key=True
    )
    prereq_topic_id = db.Column(
        db.Integer, db.ForeignKey("topics.id", ondelete="CASCADE"), primary_key=True
    )

    prereq = db.relationship("Topic", foreign_keys=[prereq_topic_id])


class LearningPath(db.Model):
    __tablename__ = "learning_paths"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(255), nullable=False)
    description = db.Column(db.Text)

    nodes = db.relationship(
        "LearningPathNode",
        backref="path",
        cascade="all, delete-orphan",
        order_by="LearningPathNode.step_order",
    )


class LearningPathNode(db.Model):
    __tablename__ = "learning_path_nodes"

    path_id = db.Column(
        db.Integer, db.ForeignKey("learning_paths.id"), primary_key=True
    )
    step_order = db.Column(db.Integer, primary_key=True)
    topic_id = db.Column(db.Integer, db.ForeignKey("topics.id"), nullable=False)

    topic = db.relationship("Topic")


class LearnerProficiency(db.Model):
    __tablename__ = "learner_proficiency"
    __table_args__ = (
        CheckConstraint("proficiency >= 0 AND proficiency <= 1", name="ck_prof_range"),
    )

    learner_id = db.Column(
        db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), primary_key=True
    )
    topic_id = db.Column(
        db.Integer, db.ForeignKey("topics.id", ondelete="CASCADE"), primary_key=True
    )
    proficiency = db.Column(db.Numeric(3, 2), nullable=False, default=Decimal("0.00"))
    last_updated = db.Column(
        db.DateTime,
        default=datetime.utcnow,
        onupdate=datetime.utcnow,
        nullable=False,
    )

    topic = db.relationship("Topic")


class ActivityLog(db.Model):
    __tablename__ = "activity_logs"

    id = db.Column(db.Integer, primary_key=True)
    learner_id = db.Column(
        db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    topic_id = db.Column(
        db.Integer, db.ForeignKey("topics.id", ondelete="SET NULL"), nullable=True
    )
    activity_type = db.Column(db.Enum(*ACTIVITY_TYPES, name="activity_type"), nullable=False)
    timestamp = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)

    topic = db.relationship("Topic")

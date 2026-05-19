"""initial schema

Revision ID: 0001
Revises:
Create Date: 2026-05-19

"""
from alembic import op
import sqlalchemy as sa


revision = "0001"
down_revision = None
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "users",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("email", sa.String(255), nullable=False, unique=True),
        sa.Column("password_hash", sa.String(255), nullable=False),
        sa.Column(
            "role",
            sa.Enum("learner", "teacher", name="user_role"),
            nullable=False,
        ),
        sa.Column("name", sa.String(100)),
        sa.Column(
            "created_at",
            sa.DateTime(),
            nullable=False,
            server_default=sa.func.current_timestamp(),
        ),
    )

    op.create_table(
        "topics",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("external_id", sa.String(50), nullable=False, unique=True),
        sa.Column("name", sa.String(255), nullable=False),
        sa.Column("description", sa.Text()),
    )

    op.create_table(
        "prerequisites",
        sa.Column("topic_id", sa.Integer(), nullable=False),
        sa.Column("prereq_topic_id", sa.Integer(), nullable=False),
        sa.ForeignKeyConstraint(["topic_id"], ["topics.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(
            ["prereq_topic_id"], ["topics.id"], ondelete="CASCADE"
        ),
        sa.PrimaryKeyConstraint("topic_id", "prereq_topic_id"),
    )

    op.create_table(
        "learning_paths",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("name", sa.String(255), nullable=False),
        sa.Column("description", sa.Text()),
    )

    op.create_table(
        "learning_path_nodes",
        sa.Column("path_id", sa.Integer(), nullable=False),
        sa.Column("step_order", sa.Integer(), nullable=False),
        sa.Column("topic_id", sa.Integer(), nullable=False),
        sa.ForeignKeyConstraint(["path_id"], ["learning_paths.id"]),
        sa.ForeignKeyConstraint(["topic_id"], ["topics.id"]),
        sa.PrimaryKeyConstraint("path_id", "step_order"),
    )

    op.create_table(
        "learner_proficiency",
        sa.Column("learner_id", sa.Integer(), nullable=False),
        sa.Column("topic_id", sa.Integer(), nullable=False),
        sa.Column(
            "proficiency", sa.Numeric(3, 2), nullable=False, server_default="0.00"
        ),
        sa.Column(
            "last_updated",
            sa.DateTime(),
            nullable=False,
            server_default=sa.func.current_timestamp(),
        ),
        sa.ForeignKeyConstraint(["learner_id"], ["users.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["topic_id"], ["topics.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("learner_id", "topic_id"),
        sa.CheckConstraint(
            "proficiency >= 0 AND proficiency <= 1", name="ck_prof_range"
        ),
    )

    op.create_table(
        "activity_logs",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("learner_id", sa.Integer(), nullable=False),
        sa.Column("topic_id", sa.Integer(), nullable=True),
        sa.Column(
            "activity_type",
            sa.Enum(
                "reading", "coding", "discussion", "quiz", name="activity_type"
            ),
            nullable=False,
        ),
        sa.Column(
            "timestamp",
            sa.DateTime(),
            nullable=False,
            server_default=sa.func.current_timestamp(),
        ),
        sa.ForeignKeyConstraint(["learner_id"], ["users.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["topic_id"], ["topics.id"], ondelete="SET NULL"),
    )
    op.create_index(
        "ix_activity_logs_learner", "activity_logs", ["learner_id"]
    )


def downgrade():
    op.drop_index("ix_activity_logs_learner", table_name="activity_logs")
    op.drop_table("activity_logs")
    op.drop_table("learner_proficiency")
    op.drop_table("learning_path_nodes")
    op.drop_table("learning_paths")
    op.drop_table("prerequisites")
    op.drop_table("topics")
    op.drop_table("users")

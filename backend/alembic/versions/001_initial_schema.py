"""initial schema

Revision ID: 001
Revises:
Create Date: 2026-05-11 01:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "001"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "conversations",
        sa.Column("id", sa.String(), nullable=False),
        sa.Column("user_id", sa.String(), nullable=False, server_default="default_user"),
        sa.Column("title", sa.String(), nullable=True),
        sa.Column("summary", sa.Text(), nullable=True),
        sa.Column("message_count", sa.Integer(), nullable=True, server_default="0"),
        sa.Column("created_at", sa.DateTime(), nullable=True),
        sa.Column("updated_at", sa.DateTime(), nullable=True),
        sa.Column("is_active", sa.Boolean(), nullable=True, server_default="1"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("idx_conversations_user", "conversations", ["user_id"])
    op.create_index("idx_conversations_active", "conversations", ["is_active"])

    op.create_table(
        "messages",
        sa.Column("id", sa.String(), nullable=False),
        sa.Column("conversation_id", sa.String(), nullable=False),
        sa.Column("user_id", sa.String(), nullable=False, server_default="default_user"),
        sa.Column("role", sa.String(), nullable=False),
        sa.Column("content", sa.Text(), nullable=False),
        sa.Column("model", sa.String(), nullable=True),
        sa.Column("provider", sa.String(), nullable=True),
        sa.Column("token_count", sa.Integer(), nullable=True),
        sa.Column("metadata", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=True),
        sa.ForeignKeyConstraint(["conversation_id"], ["conversations.id"], ),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("idx_messages_conversation", "messages", ["conversation_id", "created_at"])
    op.create_index("idx_messages_user", "messages", ["user_id"])
    op.create_index("idx_messages_created", "messages", ["created_at"])

    op.create_table(
        "user_facts",
        sa.Column("id", sa.String(), nullable=False),
        sa.Column("user_id", sa.String(), nullable=False, server_default="default_user"),
        sa.Column("category", sa.String(), nullable=False),
        sa.Column("key", sa.String(), nullable=False),
        sa.Column("value", sa.Text(), nullable=False),
        sa.Column("confidence", sa.Float(), nullable=True, server_default="0.8"),
        sa.Column("source_message_id", sa.String(), nullable=True),
        sa.Column("source_summary", sa.Text(), nullable=True),
        sa.Column("is_active", sa.Boolean(), nullable=True, server_default="1"),
        sa.Column("learned_at", sa.DateTime(), nullable=True),
        sa.Column("updated_at", sa.DateTime(), nullable=True),
        sa.Column("expires_at", sa.DateTime(), nullable=True),
        sa.ForeignKeyConstraint(["source_message_id"], ["messages.id"], ),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("idx_facts_user", "user_facts", ["user_id", "is_active"])
    op.create_index("idx_facts_category", "user_facts", ["category", "is_active"])
    op.create_index("idx_facts_unique", "user_facts", ["user_id", "category", "key"],
                    sqlite_where=sa.text("is_active = 1"), unique=True)

    op.create_table(
        "preferences",
        sa.Column("id", sa.String(), nullable=False),
        sa.Column("user_id", sa.String(), nullable=False, server_default="default_user"),
        sa.Column("domain", sa.String(), nullable=False),
        sa.Column("key", sa.String(), nullable=False),
        sa.Column("value", sa.Text(), nullable=False),
        sa.Column("source_message_id", sa.String(), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=True),
        sa.Column("updated_at", sa.DateTime(), nullable=True),
        sa.ForeignKeyConstraint(["source_message_id"], ["messages.id"], ),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("idx_prefs_unique", "preferences", ["user_id", "domain", "key"], unique=True)

    op.create_table(
        "tasks",
        sa.Column("id", sa.String(), nullable=False),
        sa.Column("user_id", sa.String(), nullable=False, server_default="default_user"),
        sa.Column("title", sa.String(), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("status", sa.String(), nullable=True, server_default="open"),
        sa.Column("priority", sa.String(), nullable=True, server_default="medium"),
        sa.Column("source_message_id", sa.String(), nullable=True),
        sa.Column("source_summary", sa.Text(), nullable=True),
        sa.Column("due_date", sa.DateTime(), nullable=True),
        sa.Column("reminder_at", sa.DateTime(), nullable=True),
        sa.Column("tags", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=True),
        sa.Column("completed_at", sa.DateTime(), nullable=True),
        sa.Column("updated_at", sa.DateTime(), nullable=True),
        sa.ForeignKeyConstraint(["source_message_id"], ["messages.id"], ),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("idx_tasks_user_status", "tasks", ["user_id", "status"])
    op.create_index("idx_tasks_due", "tasks", ["due_date"], sqlite_where=sa.text("status = 'open'"))

    op.create_table(
        "events",
        sa.Column("id", sa.String(), nullable=False),
        sa.Column("user_id", sa.String(), nullable=False, server_default="default_user"),
        sa.Column("title", sa.String(), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("start_time", sa.DateTime(), nullable=False),
        sa.Column("end_time", sa.DateTime(), nullable=True),
        sa.Column("is_all_day", sa.Boolean(), nullable=True, server_default="0"),
        sa.Column("location", sa.String(), nullable=True),
        sa.Column("recurrence", sa.Text(), nullable=True),
        sa.Column("source_message_id", sa.String(), nullable=True),
        sa.Column("source_summary", sa.Text(), nullable=True),
        sa.Column("external_id", sa.String(), nullable=True),
        sa.Column("reminder_sent", sa.Boolean(), nullable=True, server_default="0"),
        sa.Column("created_at", sa.DateTime(), nullable=True),
        sa.Column("updated_at", sa.DateTime(), nullable=True),
        sa.ForeignKeyConstraint(["source_message_id"], ["messages.id"], ),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("idx_events_user_time", "events", ["user_id", "start_time"])
    op.create_index("idx_events_upcoming", "events", ["start_time"],
                    sqlite_where=sa.text("start_time > CURRENT_TIMESTAMP"))

    op.create_table(
        "extraction_log",
        sa.Column("id", sa.String(), nullable=False),
        sa.Column("source_message_id", sa.String(), nullable=False),
        sa.Column("extraction_type", sa.String(), nullable=False),
        sa.Column("extracted_data", sa.Text(), nullable=False),
        sa.Column("model_used", sa.String(), nullable=True),
        sa.Column("tokens_used", sa.Integer(), nullable=True),
        sa.Column("duration_ms", sa.Integer(), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=True),
        sa.ForeignKeyConstraint(["source_message_id"], ["messages.id"], ),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("idx_extraction_message", "extraction_log", ["source_message_id"])


def downgrade() -> None:
    op.drop_table("extraction_log")
    op.drop_table("events")
    op.drop_table("tasks")
    op.drop_table("preferences")
    op.drop_table("user_facts")
    op.drop_table("messages")
    op.drop_table("conversations")

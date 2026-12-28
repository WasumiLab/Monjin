"""grammar cards and answers

Revision ID: bcf1cb9ff161
Revises: 8d0b9ee25e8a
"""

import sqlalchemy as sa
from alembic import op

revision: str = "bcf1cb9ff161"
down_revision: str | None = "8d0b9ee25e8a"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "grammar_answer",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("exercise", sa.String(length=64), nullable=False),
        sa.Column("word", sa.String(length=40), nullable=True),
        sa.Column("answer", sa.String(length=100), nullable=False),
        sa.Column("correct", sa.Boolean(), nullable=False),
        sa.Column("answered_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["user_account.id"],
            name=op.f("fk_grammar_answer_user_id_user_account"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_grammar_answer")),
    )
    op.create_index("ix_grammar_answer_user_id_id", "grammar_answer", ["user_id", "id"], unique=False)
    op.create_table(
        "grammar_card",
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("exercise", sa.String(length=64), nullable=False),
        sa.Column("state", sa.Integer(), nullable=False),
        sa.Column("step", sa.Integer(), nullable=True),
        sa.Column("stability", sa.Double(), nullable=False),
        sa.Column("difficulty", sa.Double(), nullable=False),
        sa.Column("due", sa.DateTime(timezone=True), nullable=False),
        sa.Column("last_review", sa.DateTime(timezone=True), nullable=False),
        sa.Column("answers", sa.Integer(), nullable=False),
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["user_account.id"],
            name=op.f("fk_grammar_card_user_id_user_account"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("user_id", "exercise", name=op.f("pk_grammar_card")),
    )


def downgrade() -> None:
    op.drop_table("grammar_card")
    op.drop_index("ix_grammar_answer_user_id_id", table_name="grammar_answer")
    op.drop_table("grammar_answer")

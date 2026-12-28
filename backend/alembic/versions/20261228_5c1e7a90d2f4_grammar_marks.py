"""grammar marks

Revision ID: 5c1e7a90d2f4
Revises: bcf1cb9ff161
"""

import sqlalchemy as sa
from alembic import op

revision: str = "5c1e7a90d2f4"
down_revision: str | None = "bcf1cb9ff161"
branch_labels = None
depends_on = None

# What a point consisted of before it had parts. Whoever finished that has earned the mark for polite.
# Written out, because content/ changes and this has to give the same result every time.
FINISHED = {
    "desu": ["topic", "statement", "question-order", "write-statement", "write-question"],
    "janai": ["choose-not", "topic", "not-order", "write-not"],
    "no-mo": ["owner", "too", "owner-order", "write-owner", "write-too"],
    "doko": ["topic", "where", "where-order", "write-where", "write-there"],
    "kudasai": ["want", "please", "want-order", "write-please", "write-this-one"],
}
# "Learning" in FSRS: the exercise was never finished.
LEARNING = 1


def upgrade() -> None:
    marks = op.create_table(
        "grammar_mark",
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("part", sa.String(length=64), nullable=False),
        sa.Column("exercises", sa.ARRAY(sa.String(length=64)), nullable=False),
        sa.Column("earned_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["user_account.id"],
            name=op.f("fk_grammar_mark_user_id_user_account"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("user_id", "part", name=op.f("pk_grammar_mark")),
    )
    card = sa.table(
        "grammar_card",
        sa.column("user_id", sa.Integer()),
        sa.column("exercise", sa.String()),
        sa.column("state", sa.Integer()),
        sa.column("last_review", sa.DateTime(timezone=True)),
    )
    for point, exercises in FINISHED.items():
        op.execute(
            marks.insert().from_select(
                ["user_id", "part", "exercises", "earned_at"],
                sa.select(
                    card.c.user_id,
                    sa.literal(f"{point}/polite"),
                    sa.literal(exercises, sa.ARRAY(sa.String())),
                    sa.func.max(card.c.last_review),
                )
                .where(card.c.exercise.in_([f"{point}/{e}" for e in exercises]), card.c.state != LEARNING)
                .group_by(card.c.user_id)
                .having(sa.func.count() == len(exercises)),
            )
        )


def downgrade() -> None:
    op.drop_table("grammar_mark")

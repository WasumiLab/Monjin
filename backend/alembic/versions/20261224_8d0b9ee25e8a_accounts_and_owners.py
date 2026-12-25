"""accounts and owners

Revision ID: 8d0b9ee25e8a
Revises: 233cfe3d9cbb
"""

import sqlalchemy as sa
from alembic import op

revision: str = "8d0b9ee25e8a"
down_revision: str | None = "233cfe3d9cbb"
branch_labels = None
depends_on = None


def _stop_if_rows_have_no_owner() -> None:
    for table in ("anki_mapping", "assessment", "profile", "sync_run", "vocab"):
        if op.get_bind().scalar(sa.text(f"SELECT EXISTS (SELECT 1 FROM {table})")):
            raise RuntimeError(
                f"The table {table} has rows from before there were accounts, and Monjin can't know whose "
                "they are. Nothing was changed. To go on using them, go back to the version of Monjin from "
                "before this update."
            )


def upgrade() -> None:
    _stop_if_rows_have_no_owner()
    op.create_table(
        "user_account",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("name", sa.String(length=32), nullable=False),
        sa.Column("password_hash", sa.String(), nullable=False),
        sa.Column("is_admin", sa.Boolean(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_user_account")),
        sa.UniqueConstraint("name", name=op.f("uq_user_account_name")),
    )
    op.create_table(
        "invitation",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("secret_hash", sa.String(length=64), nullable=False),
        sa.Column("created_by", sa.Integer(), nullable=True),
        sa.Column("makes_admin", sa.Boolean(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("used_at", sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(
            ["created_by"],
            ["user_account.id"],
            name=op.f("fk_invitation_created_by_user_account"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_invitation")),
        sa.UniqueConstraint("secret_hash", name=op.f("uq_invitation_secret_hash")),
    )
    op.create_table(
        "login_session",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("secret_hash", sa.String(length=64), nullable=False),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("stays", sa.Boolean(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("last_seen_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["user_account.id"],
            name=op.f("fk_login_session_user_id_user_account"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_login_session")),
        sa.UniqueConstraint("secret_hash", name=op.f("uq_login_session_secret_hash")),
    )
    op.create_index(op.f("ix_login_session_expires_at"), "login_session", ["expires_at"], unique=False)
    op.create_index(op.f("ix_login_session_user_id"), "login_session", ["user_id"], unique=False)
    op.create_table(
        "password_reset",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("secret_hash", sa.String(length=64), nullable=False),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("used_at", sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["user_account.id"],
            name=op.f("fk_password_reset_user_id_user_account"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_password_reset")),
        sa.UniqueConstraint("secret_hash", name=op.f("uq_password_reset_secret_hash")),
    )
    op.create_index(op.f("ix_password_reset_user_id"), "password_reset", ["user_id"], unique=False)
    op.add_column("anki_mapping", sa.Column("user_id", sa.Integer(), nullable=False))
    op.drop_constraint(op.f("uq_anki_mapping_deck_note_type"), "anki_mapping", type_="unique")
    op.create_unique_constraint("uq_anki_mapping_id_user_id", "anki_mapping", ["id", "user_id"])
    op.create_unique_constraint(
        "uq_anki_mapping_user_id_deck_note_type", "anki_mapping", ["user_id", "deck", "note_type"]
    )
    op.create_foreign_key(
        op.f("fk_anki_mapping_user_id_user_account"),
        "anki_mapping",
        "user_account",
        ["user_id"],
        ["id"],
        ondelete="CASCADE",
    )
    op.add_column("assessment", sa.Column("user_id", sa.Integer(), nullable=False))
    op.drop_index(op.f("ix_assessment_skill"), table_name="assessment")
    op.create_index("ix_assessment_user_id_skill", "assessment", ["user_id", "skill"], unique=False)
    op.create_foreign_key(
        op.f("fk_assessment_user_id_user_account"),
        "assessment",
        "user_account",
        ["user_id"],
        ["id"],
        ondelete="CASCADE",
    )
    op.add_column("profile", sa.Column("user_id", sa.Integer(), nullable=False))
    op.create_foreign_key(
        op.f("fk_profile_user_id_user_account"),
        "profile",
        "user_account",
        ["user_id"],
        ["id"],
        ondelete="CASCADE",
    )
    # Takes the old primary key and the check for a single row with it.
    op.drop_column("profile", "id")
    op.create_primary_key(op.f("pk_profile"), "profile", ["user_id"])
    op.add_column("sync_run", sa.Column("user_id", sa.Integer(), nullable=False))
    op.create_index("ix_sync_run_user_id_id", "sync_run", ["user_id", "id"], unique=False)
    op.create_foreign_key(
        op.f("fk_sync_run_user_id_user_account"),
        "sync_run",
        "user_account",
        ["user_id"],
        ["id"],
        ondelete="CASCADE",
    )
    op.add_column("vocab", sa.Column("user_id", sa.Integer(), nullable=False))
    op.drop_index(op.f("ix_vocab_state"), table_name="vocab")
    op.drop_constraint(op.f("uq_vocab_anki_note_id"), "vocab", type_="unique")
    op.create_unique_constraint("uq_vocab_user_id_anki_note_id", "vocab", ["user_id", "anki_note_id"])
    op.drop_constraint(op.f("fk_vocab_mapping_id_anki_mapping"), "vocab", type_="foreignkey")
    op.create_foreign_key(
        op.f("fk_vocab_user_id_user_account"),
        "vocab",
        "user_account",
        ["user_id"],
        ["id"],
        ondelete="CASCADE",
    )
    op.create_foreign_key(
        "fk_vocab_mapping_id_user_id_anki_mapping",
        "vocab",
        "anki_mapping",
        ["mapping_id", "user_id"],
        ["id", "user_id"],
        ondelete="CASCADE",
    )


def downgrade() -> None:
    op.drop_constraint("fk_vocab_mapping_id_user_id_anki_mapping", "vocab", type_="foreignkey")
    op.drop_constraint(op.f("fk_vocab_user_id_user_account"), "vocab", type_="foreignkey")
    op.create_foreign_key(
        op.f("fk_vocab_mapping_id_anki_mapping"),
        "vocab",
        "anki_mapping",
        ["mapping_id"],
        ["id"],
        ondelete="CASCADE",
    )
    op.drop_constraint("uq_vocab_user_id_anki_note_id", "vocab", type_="unique")
    op.create_unique_constraint(
        op.f("uq_vocab_anki_note_id"), "vocab", ["anki_note_id"], postgresql_nulls_not_distinct=False
    )
    op.create_index(op.f("ix_vocab_state"), "vocab", ["state"], unique=False)
    op.drop_column("vocab", "user_id")
    op.drop_constraint(op.f("fk_sync_run_user_id_user_account"), "sync_run", type_="foreignkey")
    op.drop_index("ix_sync_run_user_id_id", table_name="sync_run")
    op.drop_column("sync_run", "user_id")
    op.drop_constraint(op.f("fk_profile_user_id_user_account"), "profile", type_="foreignkey")
    op.drop_column("profile", "user_id")
    op.add_column("profile", sa.Column("id", sa.Integer(), autoincrement=False, nullable=False))
    op.create_primary_key(op.f("pk_profile"), "profile", ["id"])
    op.create_check_constraint(op.f("ck_profile_single_row"), "profile", "id = 1")
    op.drop_constraint(op.f("fk_assessment_user_id_user_account"), "assessment", type_="foreignkey")
    op.drop_index("ix_assessment_user_id_skill", table_name="assessment")
    op.create_index(op.f("ix_assessment_skill"), "assessment", ["skill"], unique=False)
    op.drop_column("assessment", "user_id")
    op.drop_constraint(op.f("fk_anki_mapping_user_id_user_account"), "anki_mapping", type_="foreignkey")
    op.drop_constraint("uq_anki_mapping_user_id_deck_note_type", "anki_mapping", type_="unique")
    op.drop_constraint("uq_anki_mapping_id_user_id", "anki_mapping", type_="unique")
    op.create_unique_constraint(
        op.f("uq_anki_mapping_deck_note_type"),
        "anki_mapping",
        ["deck", "note_type"],
        postgresql_nulls_not_distinct=False,
    )
    op.drop_column("anki_mapping", "user_id")
    op.drop_index(op.f("ix_password_reset_user_id"), table_name="password_reset")
    op.drop_table("password_reset")
    op.drop_index(op.f("ix_login_session_user_id"), table_name="login_session")
    op.drop_index(op.f("ix_login_session_expires_at"), table_name="login_session")
    op.drop_table("login_session")
    op.drop_table("invitation")
    op.drop_table("user_account")

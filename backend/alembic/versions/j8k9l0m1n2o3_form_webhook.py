"""Form webhook settings, attribution columns, and delivery outbox.

Revision ID: j8k9l0m1n2o3
Revises: i7j8k9l0m1n2
Create Date: 2026-12-07

Idempotent: create_all() plus schema_patch may already have added these objects.
"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op
from sqlalchemy import inspect

revision: str = "j8k9l0m1n2o3"
down_revision: Union[str, Sequence[str], None] = "i7j8k9l0m1n2"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

_ATTRIBUTION = (
    ("page_url", sa.String(2000)),
    ("page_title", sa.String(500)),
    ("referrer", sa.String(2000)),
    ("utm_source", sa.String(255)),
    ("utm_medium", sa.String(255)),
    ("utm_campaign", sa.String(255)),
    ("utm_term", sa.String(255)),
    ("utm_content", sa.String(255)),
    ("utm_id", sa.String(255)),
    ("gclid", sa.String(255)),
    ("fbclid", sa.String(255)),
    ("gbraid", sa.String(255)),
    ("wbraid", sa.String(255)),
    ("ref", sa.String(255)),
)


def _column_exists(conn, table: str, column: str) -> bool:
    insp = inspect(conn)
    if table not in insp.get_table_names():
        return False
    return column in [item["name"] for item in insp.get_columns(table)]


def _index_exists(conn, table: str, name: str) -> bool:
    insp = inspect(conn)
    if table not in insp.get_table_names():
        return False
    return any(idx.get("name") == name for idx in insp.get_indexes(table))


def upgrade() -> None:
    conn = op.get_bind()
    for table in ("leads", "contact_messages", "bookings"):
        if table not in inspect(conn).get_table_names():
            continue
        for name, col_type in _ATTRIBUTION:
            if not _column_exists(conn, table, name):
                op.add_column(table, sa.Column(name, col_type, nullable=True))

    if "site_settings" in inspect(conn).get_table_names():
        if not _column_exists(conn, "site_settings", "form_webhook_url"):
            op.add_column(
                "site_settings",
                sa.Column("form_webhook_url", sa.String(2000), nullable=True),
            )
        if not _column_exists(conn, "site_settings", "form_webhook_enabled"):
            op.add_column(
                "site_settings",
                sa.Column(
                    "form_webhook_enabled",
                    sa.Boolean(),
                    nullable=False,
                    server_default=sa.false(),
                ),
            )
        if not _column_exists(conn, "site_settings", "form_webhook_secret"):
            op.add_column(
                "site_settings",
                sa.Column("form_webhook_secret", sa.String(500), nullable=True),
            )

    if "form_webhook_deliveries" not in inspect(conn).get_table_names():
        op.create_table(
            "form_webhook_deliveries",
            sa.Column("id", sa.Integer(), primary_key=True),
            sa.Column("idempotency_key", sa.String(80), nullable=False),
            sa.Column("form_id", sa.String(50), nullable=False),
            sa.Column("event_type", sa.String(32), nullable=False),
            sa.Column("payload_json", sa.Text(), nullable=False),
            sa.Column("status", sa.String(20), nullable=False, server_default="pending"),
            sa.Column("attempts", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("next_attempt_at", sa.DateTime(), nullable=False),
            sa.Column("last_status_code", sa.Integer(), nullable=True),
            sa.Column("last_error", sa.String(500), nullable=True),
            sa.Column("created_at", sa.DateTime(), nullable=False),
            sa.Column("updated_at", sa.DateTime(), nullable=False),
        )
        op.create_index(
            "ix_form_webhook_deliveries_id", "form_webhook_deliveries", ["id"]
        )
        op.create_index(
            "ix_form_webhook_deliveries_idempotency_key",
            "form_webhook_deliveries",
            ["idempotency_key"],
            unique=True,
        )
        op.create_index(
            "ix_form_webhook_due",
            "form_webhook_deliveries",
            ["status", "next_attempt_at"],
        )


def downgrade() -> None:
    conn = op.get_bind()
    if "form_webhook_deliveries" in inspect(conn).get_table_names():
        if _index_exists(conn, "form_webhook_deliveries", "ix_form_webhook_due"):
            op.drop_index("ix_form_webhook_due", table_name="form_webhook_deliveries")
        if _index_exists(
            conn, "form_webhook_deliveries", "ix_form_webhook_deliveries_idempotency_key"
        ):
            op.drop_index(
                "ix_form_webhook_deliveries_idempotency_key",
                table_name="form_webhook_deliveries",
            )
        if _index_exists(conn, "form_webhook_deliveries", "ix_form_webhook_deliveries_id"):
            op.drop_index("ix_form_webhook_deliveries_id", table_name="form_webhook_deliveries")
        op.drop_table("form_webhook_deliveries")

    if "site_settings" in inspect(conn).get_table_names():
        for column in ("form_webhook_secret", "form_webhook_enabled", "form_webhook_url"):
            if _column_exists(conn, "site_settings", column):
                op.drop_column("site_settings", column)

    for table in ("bookings", "contact_messages", "leads"):
        if table not in inspect(conn).get_table_names():
            continue
        for name, _col_type in reversed(_ATTRIBUTION):
            if _column_exists(conn, table, name):
                op.drop_column(table, name)

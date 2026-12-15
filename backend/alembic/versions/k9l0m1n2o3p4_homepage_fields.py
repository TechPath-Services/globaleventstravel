"""Homepage fields and lookup indexes.

Revision ID: k9l0m1n2o3p4
Revises: j8k9l0m1n2o3
Create Date: 2026-12-15

Idempotent: create_all() plus schema_patch may already have added these objects.
"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op
from sqlalchemy import inspect

revision: str = "k9l0m1n2o3p4"
down_revision: Union[str, Sequence[str], None] = "j8k9l0m1n2o3"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

_INDEXES = (
    ("treks", "ix_treks_status", ["status"]),
    ("treks", "ix_treks_featured", ["featured"]),
    ("treks", "ix_treks_best_seller", ["best_seller"]),
    ("treks", "ix_treks_price", ["price"]),
    ("treks", "ix_treks_pickup_city", ["pickup_city"]),
    ("treks", "ix_treks_location", ["location"]),
    ("treks", "ix_treks_difficulty", ["difficulty"]),
    ("treks", "ix_treks_display_order", ["display_order"]),
    ("treks", "ix_treks_status_featured_order", ["status", "featured", "display_order"]),
    ("treks", "ix_treks_status_price", ["status", "price"]),
    ("expeditions", "ix_expeditions_status", ["status"]),
    ("expeditions", "ix_expeditions_featured", ["featured"]),
    ("expeditions", "ix_expeditions_price", ["price"]),
    ("expeditions", "ix_expeditions_difficulty", ["difficulty"]),
    ("expeditions", "ix_expeditions_status_featured", ["status", "featured"]),
    ("departure_cities", "ix_departure_cities_is_published", ["is_published"]),
    ("departure_cities", "ix_departure_cities_display_order", ["display_order"]),
    (
        "departure_cities",
        "ix_departure_cities_published_order",
        ["is_published", "display_order"],
    ),
    ("google_reviews", "ix_google_reviews_place_time", ["place_id", "review_time"]),
    ("google_reviews", "ix_google_reviews_rating", ["rating"]),
)


def _columns(table: str) -> set:
    bind = op.get_bind()
    return {col["name"] for col in inspect(bind).get_columns(table)}


def _has_index(table: str, name: str, columns: list) -> bool:
    bind = op.get_bind()
    for idx in inspect(bind).get_indexes(table):
        if idx.get("name") == name or idx.get("column_names") == columns:
            return True
    return False


def upgrade() -> None:
    bind = op.get_bind()
    tables = set(inspect(bind).get_table_names())
    flag = sa.Boolean()

    if "treks" in tables:
        present = _columns("treks")
        if "best_seller" not in present:
            op.add_column(
                "treks",
                sa.Column("best_seller", flag, nullable=False, server_default=sa.false()),
            )
        if "display_order" not in present:
            op.add_column(
                "treks",
                sa.Column("display_order", sa.Integer(), nullable=False, server_default="0"),
            )

    if "departure_cities" in tables:
        present = _columns("departure_cities")
        if "featured_trek_id" not in present:
            op.add_column(
                "departure_cities",
                sa.Column("featured_trek_id", sa.Integer(), nullable=True),
            )
        if "route_stops" not in present:
            op.add_column("departure_cities", sa.Column("route_stops", sa.JSON(), nullable=True))
        if "travel_note" not in present:
            op.add_column("departure_cities", sa.Column("travel_note", sa.Text(), nullable=True))

    for table, name, columns in _INDEXES:
        if table not in tables or _has_index(table, name, columns):
            continue
        op.create_index(name, table, columns)


def downgrade() -> None:
    bind = op.get_bind()
    tables = set(inspect(bind).get_table_names())
    for table, name, columns in reversed(_INDEXES):
        if table in tables and _has_index(table, name, columns):
            op.drop_index(name, table_name=table)
    if "departure_cities" in tables:
        present = _columns("departure_cities")
        for column in ("travel_note", "route_stops", "featured_trek_id"):
            if column in present:
                op.drop_column("departure_cities", column)
    if "treks" in tables:
        present = _columns("treks")
        for column in ("display_order", "best_seller"):
            if column in present:
                op.drop_column("treks", column)

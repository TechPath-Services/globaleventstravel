"""Dynamic SEO pages, revisions, previews, and admin redirects.

Revision ID: l0m1n2o3p4q5
Revises: k9l0m1n2o3p4
Create Date: 2026-12-23

Idempotent: create_all() may already have created these tables in dev/test environments.
"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op
from sqlalchemy import inspect

revision: str = "l0m1n2o3p4q5"
down_revision: Union[str, Sequence[str], None] = "k9l0m1n2o3p4"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    bind = op.get_bind()
    existing = set(inspect(bind).get_table_names())

    if "seo_pages" not in existing:
        op.create_table(
            "seo_pages",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("slug", sa.String(length=255), nullable=False),
            sa.Column("page_type", sa.String(length=40), nullable=False, server_default="collection"),
            sa.Column("title", sa.String(length=255), nullable=False),
            sa.Column("h1", sa.String(length=255), nullable=True),
            sa.Column("subtitle", sa.String(length=500), nullable=True),
            sa.Column("hero_image", sa.String(length=500), nullable=True),
            sa.Column("hero_image_alt", sa.String(length=500), nullable=True),
            sa.Column("answer_summary", sa.Text(), nullable=True),
            sa.Column("intro_html", sa.Text(), nullable=True),
            sa.Column("body_html", sa.Text(), nullable=True),
            sa.Column("howto", sa.JSON(), nullable=True),
            sa.Column("trek_filter", sa.JSON(), nullable=True),
            sa.Column("pinned_trek_ids", sa.JSON(), nullable=True),
            sa.Column("excluded_trek_ids", sa.JSON(), nullable=True),
            sa.Column("min_treks", sa.Integer(), nullable=False, server_default="3"),
            sa.Column("faqs", sa.JSON(), nullable=True),
            sa.Column("related_links", sa.JSON(), nullable=True),
            sa.Column(
                "departure_city_id",
                sa.Integer(),
                sa.ForeignKey("departure_cities.id", ondelete="SET NULL"),
                nullable=True,
            ),
            sa.Column("meta_title", sa.String(length=255), nullable=True),
            sa.Column("meta_description", sa.String(length=500), nullable=True),
            sa.Column("focus_keyword", sa.String(length=255), nullable=True),
            sa.Column("canonical_url", sa.String(length=500), nullable=True),
            sa.Column("og_image", sa.String(length=500), nullable=True),
            sa.Column("noindex", sa.Boolean(), nullable=False, server_default=sa.false()),
            sa.Column("schema_type", sa.String(length=32), nullable=False, server_default="CollectionPage"),
            sa.Column("status", sa.String(length=32), nullable=False, server_default="draft"),
            sa.Column("published_at", sa.DateTime(), nullable=True),
            sa.Column("last_reviewed_at", sa.DateTime(), nullable=True),
            sa.Column("seo_score", sa.Integer(), nullable=True),
            sa.Column("notes", sa.Text(), nullable=True),
            sa.Column(
                "author_id",
                sa.Integer(),
                sa.ForeignKey("users.id", ondelete="SET NULL"),
                nullable=True,
            ),
            sa.Column("created_at", sa.DateTime(), nullable=False, server_default=sa.func.now()),
            sa.Column("updated_at", sa.DateTime(), nullable=False, server_default=sa.func.now()),
            sa.UniqueConstraint("slug", name="uq_seo_pages_slug"),
        )
        op.create_index("ix_seo_pages_slug", "seo_pages", ["slug"], unique=True)
        op.create_index("ix_seo_pages_status", "seo_pages", ["status"])
        op.create_index("ix_seo_pages_status_noindex", "seo_pages", ["status", "noindex"])
        op.create_index("ix_seo_pages_page_type", "seo_pages", ["page_type"])

    if "seo_page_revisions" not in existing:
        op.create_table(
            "seo_page_revisions",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column(
                "page_id",
                sa.Integer(),
                sa.ForeignKey("seo_pages.id", ondelete="CASCADE"),
                nullable=False,
            ),
            sa.Column(
                "author_id",
                sa.Integer(),
                sa.ForeignKey("users.id", ondelete="SET NULL"),
                nullable=True,
            ),
            sa.Column("snapshot", sa.Text(), nullable=False),
            sa.Column("created_at", sa.DateTime(), nullable=False, server_default=sa.func.now()),
        )
        op.create_index("ix_seo_page_revisions_page_id", "seo_page_revisions", ["page_id"])

    if "seo_page_previews" not in existing:
        op.create_table(
            "seo_page_previews",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("token", sa.String(length=64), nullable=False),
            sa.Column("payload", sa.Text(), nullable=False),
            sa.Column("expires_at", sa.DateTime(), nullable=False),
            sa.Column("created_at", sa.DateTime(), nullable=False, server_default=sa.func.now()),
            sa.UniqueConstraint("token", name="uq_seo_page_previews_token"),
        )
        op.create_index("ix_seo_page_previews_token", "seo_page_previews", ["token"], unique=True)

    if "seo_redirects" not in existing:
        op.create_table(
            "seo_redirects",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("source_path", sa.String(length=500), nullable=False),
            sa.Column("target_url", sa.String(length=1000), nullable=False),
            sa.Column("status_code", sa.Integer(), nullable=False, server_default="301"),
            sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.true()),
            sa.Column("notes", sa.String(length=500), nullable=True),
            sa.Column("created_at", sa.DateTime(), nullable=False, server_default=sa.func.now()),
            sa.Column("updated_at", sa.DateTime(), nullable=False, server_default=sa.func.now()),
            sa.UniqueConstraint("source_path", name="uq_seo_redirects_source_path"),
        )
        op.create_index("ix_seo_redirects_source_path", "seo_redirects", ["source_path"], unique=True)
        op.create_index("ix_seo_redirects_is_active", "seo_redirects", ["is_active"])


def downgrade() -> None:
    bind = op.get_bind()
    existing = set(inspect(bind).get_table_names())
    for table in ("seo_redirects", "seo_page_previews", "seo_page_revisions", "seo_pages"):
        if table in existing:
            op.drop_table(table)

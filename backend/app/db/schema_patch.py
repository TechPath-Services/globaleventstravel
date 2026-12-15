"""
Additive column patches for existing databases (create_all() never ALTERs existing tables).
"""

from sqlalchemy import inspect, text
from sqlalchemy.engine import Engine


def ensure_lookup_indexes(engine: Engine) -> None:
    """
    Index trek child rows used by the public trek page.

    create_all() does not ALTER existing tables, and a missing trek_id index turns
    the batch/itinerary reads into full scans on MySQL databases created earlier.
    """
    wanted = [
        ("trek_images", "ix_trek_images_trek_id", ["trek_id"]),
        ("itinerary_days", "ix_itinerary_days_trek_id", ["trek_id"]),
        ("trek_faqs", "ix_trek_faqs_trek_id", ["trek_id"]),
        ("trek_batches", "ix_trek_batches_trek_start", ["trek_id", "start_date"]),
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
    ]
    try:
        inspector = inspect(engine)
        tables = set(inspector.get_table_names())
        for table, name, columns in wanted:
            if table not in tables:
                continue
            existing = inspector.get_indexes(table)
            covered = any(
                idx.get("column_names") == columns or idx.get("name") == name for idx in existing
            )
            if covered:
                continue
            column_sql = ", ".join(columns)
            with engine.begin() as conn:
                conn.execute(text(f"CREATE INDEX {name} ON {table} ({column_sql})"))
            print(f"[OK] Added index {name} on {table}({column_sql})")
    except Exception as e:
        print(f"Warning: could not ensure trek lookup indexes: {e}")


def ensure_additive_columns(engine: Engine) -> None:
    """Add nullable columns introduced after a table was first created. Safe to run repeatedly."""
    try:
        inspector = inspect(engine)
        tables = inspector.get_table_names()
        dialect = engine.dialect.name
        json_null = "JSON" if dialect == "sqlite" else "JSON NULL"

        if "blog_posts" in tables:
            columns = {col["name"] for col in inspector.get_columns("blog_posts")}
            if "structured_data" not in columns:
                with engine.begin() as conn:
                    conn.execute(
                        text(f"ALTER TABLE blog_posts ADD COLUMN structured_data {json_null}")
                    )
                print("[OK] Added blog_posts.structured_data column")

        if "treks" in tables:
            trek_columns = {col["name"] for col in inspector.get_columns("treks")}
            flag = (
                "BOOLEAN NOT NULL DEFAULT 0"
                if dialect == "sqlite"
                else "TINYINT(1) NOT NULL DEFAULT 0"
            )
            additive = {
                "start_point": "VARCHAR(120)",
                "end_point": "VARCHAR(120)",
                "pickup_city": "VARCHAR(120)",
                "pickup_time": "VARCHAR(50)",
                "quiz_tags": json_null,
                "quiz_persona": "VARCHAR(120)",
                "quiz_share_line": "VARCHAR(255)",
                "best_seller": flag,
                "display_order": "INTEGER NOT NULL DEFAULT 0",
            }
            with engine.begin() as conn:
                for column, ddl in additive.items():
                    if column not in trek_columns:
                        conn.execute(text(f"ALTER TABLE treks ADD COLUMN {column} {ddl}"))
                        print(f"[OK] Added treks.{column} column")

        if "departure_cities" in tables:
            city_columns = {col["name"] for col in inspector.get_columns("departure_cities")}
            city_additive = {
                "featured_trek_id": "INTEGER",
                "route_stops": json_null,
                "travel_note": "TEXT",
            }
            with engine.begin() as conn:
                for column, ddl in city_additive.items():
                    if column not in city_columns:
                        conn.execute(
                            text(f"ALTER TABLE departure_cities ADD COLUMN {column} {ddl}")
                        )
                        print(f"[OK] Added departure_cities.{column} column")

        _ensure_form_attribution(engine, inspector, tables)
        _ensure_form_webhook_settings(engine, inspector, tables, dialect)
    except Exception as e:
        print(f"Warning: could not ensure additive columns: {e}")


_ATTRIBUTION_COLUMNS = {
    "page_url": "VARCHAR(2000)",
    "page_title": "VARCHAR(500)",
    "referrer": "VARCHAR(2000)",
    "utm_source": "VARCHAR(255)",
    "utm_medium": "VARCHAR(255)",
    "utm_campaign": "VARCHAR(255)",
    "utm_term": "VARCHAR(255)",
    "utm_content": "VARCHAR(255)",
    "utm_id": "VARCHAR(255)",
    "gclid": "VARCHAR(255)",
    "fbclid": "VARCHAR(255)",
    "gbraid": "VARCHAR(255)",
    "wbraid": "VARCHAR(255)",
    "ref": "VARCHAR(255)",
}


def _ensure_form_attribution(engine: Engine, inspector, tables) -> None:
    """Attribution columns on tables that already existed before this feature."""
    for table in ("leads", "contact_messages", "bookings"):
        if table not in tables:
            continue
        present = {col["name"] for col in inspector.get_columns(table)}
        missing = {
            column: ddl for column, ddl in _ATTRIBUTION_COLUMNS.items() if column not in present
        }
        if not missing:
            continue
        with engine.begin() as conn:
            for column, ddl in missing.items():
                conn.execute(text(f"ALTER TABLE {table} ADD COLUMN {column} {ddl}"))
                print(f"[OK] Added {table}.{column} column")


def _ensure_form_webhook_settings(engine: Engine, inspector, tables, dialect: str) -> None:
    if "site_settings" not in tables:
        return
    present = {col["name"] for col in inspector.get_columns("site_settings")}
    enabled = (
        "BOOLEAN NOT NULL DEFAULT 0" if dialect == "sqlite" else "TINYINT(1) NOT NULL DEFAULT 0"
    )
    additions = {
        "form_webhook_url": "VARCHAR(2000)",
        "form_webhook_enabled": enabled,
        "form_webhook_secret": "VARCHAR(500)",
    }
    missing = {column: ddl for column, ddl in additions.items() if column not in present}
    if not missing:
        return
    with engine.begin() as conn:
        for column, ddl in missing.items():
            conn.execute(text(f"ALTER TABLE site_settings ADD COLUMN {column} {ddl}"))
            print(f"[OK] Added site_settings.{column} column")

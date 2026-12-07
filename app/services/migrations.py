"""Small, explicit migration runner for the two SQLite database binds."""

from datetime import datetime, timezone

from sqlalchemy import event, text

from app.extensions import db
from migrations.versions.v001_initial import upgrade as initial_upgrade

MIGRATIONS = ((1, initial_upgrade),)
BIND_NAMES = (None, "audit")


def _sqlite_foreign_keys(engine):
    def enable(dbapi_connection, _connection_record):
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()

    if engine.dialect.name == "sqlite":
        event.listen(engine, "connect", enable)


def _metadata_for(bind_name):
    return db.metadatas[bind_name]


def upgrade_databases():
    """Apply unapplied migrations independently to the primary and audit databases."""
    engines = {None: db.engine, "audit": db.engines["audit"]}
    applied_versions = {}
    for bind_name in BIND_NAMES:
        engine = engines[bind_name]
        _sqlite_foreign_keys(engine)
        with engine.begin() as connection:
            connection.execute(text(
                "CREATE TABLE IF NOT EXISTS schema_migrations ("
                "version INTEGER PRIMARY KEY, applied_at TEXT NOT NULL)"
            ))
            current = connection.execute(text("SELECT COALESCE(MAX(version), 0) FROM schema_migrations")).scalar_one()
            for version, migration in MIGRATIONS:
                if version <= current:
                    continue
                migration(connection, _metadata_for(bind_name))
                connection.execute(
                    text("INSERT INTO schema_migrations (version, applied_at) VALUES (:version, :applied_at)"),
                    {"version": version, "applied_at": datetime.now(timezone.utc).isoformat()},
                )
                current = version
            applied_versions["application" if bind_name is None else bind_name] = current
    return applied_versions

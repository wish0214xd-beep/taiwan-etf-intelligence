from pathlib import Path

from sqlalchemy import text

from app.database import engine


PROJECT_ROOT = Path(__file__).resolve().parents[2]
MIGRATIONS_DIR = PROJECT_ROOT / "database" / "migrations"


def run_migrations():
    with engine.begin() as db:
        db.execute(text("""
            CREATE TABLE IF NOT EXISTS schema_migrations (
                version VARCHAR(100) PRIMARY KEY,
                applied_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
                description TEXT
            )
        """))

        applied = {
            row[0]
            for row in db.execute(
                text("SELECT version FROM schema_migrations")
            )
        }

        for migration_file in sorted(MIGRATIONS_DIR.glob("*.sql")):
            version = migration_file.name.split("_", 1)[0]

            if version in applied:
                print(f"SKIPPED: {migration_file.name}")
                continue

            sql = migration_file.read_text(encoding="utf-8")
            db.execute(text(sql))

            db.execute(
                text("""
                    INSERT INTO schema_migrations (
                        version,
                        description
                    )
                    VALUES (:version, :description)
                """),
                {
                    "version": version,
                    "description": migration_file.stem,
                },
            )

            print(f"APPLIED: {migration_file.name}")


if __name__ == "__main__":
    run_migrations()
    print("MIGRATIONS COMPLETE")

from sqlalchemy import text

from app.database import SessionLocal


SOURCE = {
    "code": "TWSE_OPENAPI",
    "name": "臺灣證券交易所 OpenAPI",
    "base_url": "https://openapi.twse.com.tw/v1",
    "access_mode": "manual",
    "usage_terms_reviewed": False,
    "enabled": False,
    "notes": "公開再散布授權尚未確認；禁止自動擷取及公開發布。",
}


def initialize_data_source():
    with SessionLocal.begin() as db:
        db.execute(
            text("""
                INSERT INTO data_sources (
                    code,
                    name,
                    base_url,
                    access_mode,
                    usage_terms_reviewed,
                    enabled,
                    notes
                )
                VALUES (
                    :code,
                    :name,
                    :base_url,
                    :access_mode,
                    :usage_terms_reviewed,
                    :enabled,
                    :notes
                )
                ON CONFLICT (code) DO NOTHING
            """),
            SOURCE,
        )

        result = db.execute(
            text("""
                SELECT id, code, name, enabled, usage_terms_reviewed
                FROM data_sources
                WHERE code = :code
            """),
            {"code": SOURCE["code"]},
        )

        return result.mappings().one()


if __name__ == "__main__":
    source = initialize_data_source()
    print("DATA SOURCE INITIALIZED")
    print(dict(source))

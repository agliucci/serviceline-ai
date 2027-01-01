"""Initial schema from supabase/migrations/20260818000000_init.sql"""

from __future__ import annotations

from pathlib import Path

from alembic import op

revision = "0001_init"
down_revision = None
branch_labels = None
depends_on = None

# A copy of supabase/migrations lives here because the Docker build only sees apps/api.
SQL_PATH = Path(__file__).resolve().parents[1] / "sql" / "20260818000000_init.sql"


def upgrade() -> None:
    conn = op.get_bind()
    # Ensure local auth shim exists when not running on hosted Supabase.
    conn.exec_driver_sql("CREATE SCHEMA IF NOT EXISTS auth")
    conn.exec_driver_sql(
        """
        CREATE TABLE IF NOT EXISTS auth.users (
            id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            email text UNIQUE,
            encrypted_password text,
            email_confirmed_at timestamptz,
            created_at timestamptz NOT NULL DEFAULT now(),
            updated_at timestamptz NOT NULL DEFAULT now(),
            raw_app_meta_data jsonb NOT NULL DEFAULT '{}'::jsonb,
            raw_user_meta_data jsonb NOT NULL DEFAULT '{}'::jsonb,
            is_anonymous boolean NOT NULL DEFAULT false
        )
        """
    )
    conn.exec_driver_sql(
        """
        CREATE OR REPLACE FUNCTION auth.uid()
        RETURNS uuid LANGUAGE sql STABLE AS $$
          SELECT NULLIF(current_setting('request.jwt.claim.sub', true), '')::uuid
        $$
        """
    )
    conn.exec_driver_sql(
        """
        DO $$ BEGIN
          IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'authenticated') THEN
            CREATE ROLE authenticated NOLOGIN;
          END IF;
        END $$;
        """
    )
    sql = SQL_PATH.read_text(encoding="utf-8")
    sql = sql.replace("BEGIN;", "").replace("COMMIT;", "")
    dbapi = conn.connection.dbapi_connection
    with dbapi.cursor() as cur:
        cur.execute(sql)
    conn.exec_driver_sql("GRANT USAGE ON SCHEMA public TO authenticated")
    conn.exec_driver_sql("GRANT SELECT, INSERT, UPDATE, DELETE ON ALL TABLES IN SCHEMA public TO authenticated")
    conn.exec_driver_sql("GRANT USAGE, SELECT ON ALL SEQUENCES IN SCHEMA public TO authenticated")
    conn.exec_driver_sql("GRANT EXECUTE ON ALL FUNCTIONS IN SCHEMA public TO authenticated")


def downgrade() -> None:
    raise RuntimeError("Downgrade of initial schema is not supported; restore from backup.")

from pathlib import Path

API_ROOT = Path(__file__).resolve().parents[1]
NAME = "20260818000000_init.sql"


def test_packaged_sql_matches_supabase_migration() -> None:
    packaged = API_ROOT / "alembic" / "sql" / NAME
    source = API_ROOT.parents[1] / "supabase" / "migrations" / NAME
    assert packaged.read_text() == source.read_text()

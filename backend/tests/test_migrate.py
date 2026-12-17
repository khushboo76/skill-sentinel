from sqlalchemy import create_engine, inspect, text

from app import migrate


def test_old_database_is_upgraded_in_place(tmp_path):
    engine = create_engine(f"sqlite:///{tmp_path}/old.db")
    with engine.begin() as c:  # the users table as the first version made it
        c.execute(text("CREATE TABLE users (id INTEGER PRIMARY KEY, username VARCHAR(50) NOT NULL, email VARCHAR(255) NOT NULL, "
                       "hashed_password VARCHAR(255) NOT NULL, github_username VARCHAR(100), leetcode_username VARCHAR(100), "
                       "last_sync_at DATETIME, sync_status VARCHAR(20), sync_error TEXT, leetcode_stats TEXT, created_at DATETIME)"))
        c.execute(text("INSERT INTO users (id, username, email, hashed_password, sync_status) VALUES (1, 'old', 'o@x.io', 'h', 'idle')"))
    migrate.upgrade(engine)
    cols = {c["name"] for c in inspect(engine).get_columns("users")}
    assert {"email_verified", "has_password", "token_version", "google_sub", "github_id", "leetcode_verified"} <= cols
    assert "auth_tokens" in inspect(engine).get_table_names()
    with engine.connect() as c:
        row = c.execute(text("SELECT email_verified, has_password, token_version FROM users WHERE id=1")).one()
    assert tuple(row) == (0, 1, 0)  # existing users keep working; only the email counts as unverified
    migrate.upgrade(engine)  # idempotent

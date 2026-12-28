"""Initialize a dedicated local PostgreSQL database and write its development settings."""
import argparse
import os
import secrets
from pathlib import Path

import psycopg
from psycopg import sql
from pwdlib import PasswordHash

ROOT = Path(__file__).resolve().parents[1]
ROLE = "campus_survey_app"
DATABASE = "campus_survey"


def write_settings(settings, password, admin_password, base_url):
    secret = secrets.token_urlsafe(48)
    hashed = PasswordHash.recommended().hash(admin_password)
    with open(settings, "x", encoding="utf8", opener=lambda filename, flags: os.open(filename, flags, 0o600)) as output:
        output.write(
            f"SURVEY_DATABASE_URL=postgresql+psycopg://{ROLE}:{password}@127.0.0.1:5432/{DATABASE}\n"
            f"SURVEY_ADMIN_USERNAME=admin\nSURVEY_ADMIN_PASSWORD_HASH='{hashed}'\n"
            f"SURVEY_SESSION_SECRET={secret}\nSURVEY_PUBLIC_BASE_URL={base_url.rstrip('/')}\n"
        )


def initialize():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base-url", default="http://127.0.0.1:5091")
    parser.add_argument("--password", default="SurveyDemo2026")
    args = parser.parse_args()
    settings = ROOT / ".env"
    if settings.exists():
        print("已存在 .env，沿用当前配置")
        return
    password = secrets.token_urlsafe(28)
    with psycopg.connect(dbname="postgres", autocommit=True) as connection:
        role_exists = connection.execute("SELECT 1 FROM pg_roles WHERE rolname = %s", (ROLE,)).fetchone()
        database_exists = connection.execute("SELECT 1 FROM pg_database WHERE datname = %s", (DATABASE,)).fetchone()
        if role_exists or database_exists:
            raise SystemExit("数据库或应用角色已经存在，请按 README 恢复 .env 或配置独立的数据库。")
        connection.execute(sql.SQL("CREATE ROLE {} LOGIN PASSWORD {}").format(sql.Identifier(ROLE), sql.Literal(password)))
        try:
            connection.execute(sql.SQL("CREATE DATABASE {} OWNER {}").format(sql.Identifier(DATABASE), sql.Identifier(ROLE)))
        except Exception:
            connection.execute(sql.SQL("DROP ROLE {}").format(sql.Identifier(ROLE)))
            raise
    write_settings(settings, password, args.password, args.base_url)
    print("已创建独立 PostgreSQL 数据库和本地配置")


if __name__ == "__main__":
    initialize()

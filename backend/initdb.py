"""Provision only the dedicated local SkillLens cluster."""

import secrets
from pathlib import Path

import psycopg
from psycopg import sql

key = Path(".local/appkey")
with psycopg.connect(
    host="127.0.0.1",
    port=55432,
    user="skilladmin",
    dbname="postgres",
    password=Path(".local/pgpass").read_text().strip(),
    autocommit=True,
) as c:
    if not Path(c.execute("show data_directory").fetchone()[0]).samefile(".local/db"):
        raise RuntimeError("Unexpected cluster")
    if not key.exists():
        key.write_text(secrets.token_hex(32))
    if not c.execute("select 1 from pg_roles where rolname='skilllens'").fetchone():
        c.execute(
            sql.SQL("create role skilllens login password {}").format(
                sql.Literal(key.read_text())
            )
        )
    if not c.execute("select 1 from pg_database where datname='skilllens'").fetchone():
        c.execute("create database skilllens owner skilllens")

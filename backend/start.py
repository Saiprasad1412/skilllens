"""Hosted entrypoint. Never bootstrap a workstation database."""

import os

import uvicorn
from alembic import command
from alembic.config import Config
from alembic.script import ScriptDirectory
from sqlalchemy import text


def check_schema(engine):
    config = Config("alembic.ini")
    head = ScriptDirectory.from_config(config).get_current_head()
    with engine.begin() as conn:
        relations = set(
            conn.execute(
                text("""
            select n.nspname, c.relname from pg_class c
            join pg_namespace n on n.oid=c.relnamespace
            where n.nspname !~ '^pg_' and n.nspname <> 'information_schema'
        """)
            )
        )
        if not relations and os.getenv("SKILLLENS_INIT_EMPTY_DB") == "1":
            config.attributes["connection"] = conn
            command.upgrade(config, "head")
        elif ("public", "alembic_version") not in relations:
            raise RuntimeError("Expected a fresh, explicitly enabled database")
        if conn.execute(
            text("select version_num from public.alembic_version")
        ).scalars().all() != [head]:
            raise RuntimeError("Unexpected database revision")


def start():
    if os.getenv("SKILLLENS_HOSTED") != "1":
        raise RuntimeError("Hosted mode required")
    from backend.app.accounts import engine

    if engine is not None:
        try:
            check_schema(engine)
        except Exception:  # noqa: BLE001 - suppress driver and migration details in hosted logs
            raise RuntimeError(
                "Database startup failed. Check connectivity, initialization and revision."
            ) from None
    uvicorn.run(
        "backend.app.main:app",
        host="0.0.0.0",
        port=int(os.getenv("PORT", "10000")),
        workers=1,
        limit_concurrency=12,
        access_log=False,
        proxy_headers=False,
    )


if __name__ == "__main__":
    start()

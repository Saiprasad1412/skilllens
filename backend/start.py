"""Hosted entrypoint. Never bootstrap a workstation database."""

import os

import uvicorn
from alembic import command
from alembic.config import Config
from alembic.script import ScriptDirectory
from sqlalchemy import inspect, text


def start():
    if os.getenv("SKILLLENS_HOSTED") != "1":
        raise RuntimeError("Hosted mode required")
    from backend.app.accounts import engine

    if engine is not None:
        config = Config("alembic.ini")
        tables = inspect(engine).get_table_names()
        if not tables and os.getenv("SKILLLENS_INIT_EMPTY_DB") == "1":
            command.upgrade(config, "head")
        elif "alembic_version" in tables:
            with engine.connect() as conn:
                if (
                    conn.execute(
                        text("select version_num from alembic_version")
                    ).scalar_one()
                    != ScriptDirectory.from_config(config).get_current_head()
                ):
                    raise RuntimeError("Unexpected database revision")
        else:
            raise RuntimeError("Expected a fresh, explicitly enabled database")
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

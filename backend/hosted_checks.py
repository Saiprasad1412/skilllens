"""Run in a separate interpreter after static export. No database connections."""

import os
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

import certifi
from fastapi.testclient import TestClient


def check():
    from backend import start
    from backend.app import accounts, main, settings

    engine = accounts.engine
    _, params = engine.dialect.create_connect_args(engine.url)
    assert params["sslmode"] == "verify-full"
    assert params["sslrootcert"] == certifi.where()
    assert params["channel_binding"] == "require"
    assert engine.pool._pre_ping and engine.pool.timeout() == 5
    key = "x" * 32

    def parse(host, query=""):
        return settings.hosted_database(
            f"postgres://demo:example@{host}/demo{query}", key
        )

    host = engine.url.host
    assert parse(host, "?channel_binding=prefer").query["channel_binding"] == "prefer"
    assert parse("dpg-demo").host == "dpg-demo"
    for bad in [
        "localhost",
        "127.0.0.1",
        "ep-x.neon.tech.example.org",
        "evilneon.tech",
        "ep-test,localhost.aws.neon.tech",
        "dpg-demo,localhost",
    ]:
        try:
            parse(bad)
        except RuntimeError:
            continue
        raise AssertionError(bad)
    for query in [
        "?hostaddr=127.0.0.1",
        "?sslmode=disable",
        "?sslrootcert=custom",
        "?channel_binding=disable",
        "?options=x",
        "?sslmode=require&sslmode=require",
    ]:
        try:
            parse(host, query)
        except RuntimeError:
            continue
        raise AssertionError(query)

    head = start.ScriptDirectory.from_config(
        start.Config("alembic.ini")
    ).get_current_head()
    for relations, flag, version, valid in [
        ([], "0", head, False),
        ([], "1", head, True),
        ([("other", "data")], "1", head, False),
        ([("public", "alembic_version")], "1", "obsolete", False),
        ([("public", "alembic_version")], "0", head, True),
    ]:
        fake = MagicMock()
        rev = MagicMock()
        rev.scalars.return_value.all.return_value = [version]
        fake.begin.return_value.__enter__.return_value.execute.side_effect = [
            relations,
            rev,
        ]
        with (
            patch.dict(os.environ, SKILLLENS_INIT_EMPTY_DB=flag),
            patch.object(start.command, "upgrade") as upgrade,
        ):
            try:
                start.check_schema(fake)
            except RuntimeError:
                assert not valid
            else:
                assert valid
            assert upgrade.call_count == int(not relations and flag == "1")

    with TestClient(main.app, base_url=settings.origin) as client:
        assert client.get("/api/v1/capabilities").json() == {"accounts": True}
        path = "/api/v1/login"
        headers = {"origin": settings.origin, "X-SkillLens": "1"}
        assert client.post(path, headers={"X-SkillLens": "1"}).status_code == 403
        assert client.post(path, headers={"origin": settings.origin}).status_code == 403
        assert (
            client.post(
                path, headers={**headers, "origin": "https://example.org"}
            ).status_code
            == 403
        )
        assert (
            client.post(path, headers=headers, content=b"x" * 4097).status_code == 413
        )
        assert (
            client.post(
                "/api/v1/jobs", headers=headers, content=b"x" * 40001
            ).status_code
            == 413
        )
        assert client.post("/api/v1/analyze/pdf", headers=headers).status_code == 403
        with patch.object(accounts, "db") as db:
            conn = db.return_value.__enter__.return_value
            row = conn.execute.return_value
            row.first.return_value = SimpleNamespace(
                id=7, password_hash=accounts.hasher.hash("example password")
            )
            r = client.post(
                path,
                headers=headers,
                json={"email": "demo@example.test", "password": "example password"},
            )
            assert r.status_code == 200
            cookie = r.headers["set-cookie"].lower()
            assert all(
                k in cookie
                for k in ("secure", "httponly", "samesite=strict", "path=/api/v1")
            )
            row.scalar_one_or_none.return_value = None
            assert client.get("/api/v1/history/88/job").status_code == 404
            sql, params = conn.execute.call_args.args
            assert "owner_id=:u" in str(sql) and params == {"u": 7, "i": 88}
        assert (
            client.post(
                "/api/v1/analyze/pdf",
                headers={**headers, "X-SkillLens": "guest"},
                content=b"x" * (main.LIMIT + 1),
            ).status_code
            == 413
        )
        main.calls.clear()
        for _ in range(30):
            assert client.post(path, headers=headers, json={}).status_code == 422
        assert client.post(path, headers=headers, json={}).status_code == 429
    print("Hosted configuration, startup and request checks passed")


if __name__ == "__main__":
    with (
        patch.dict(
            os.environ,
            SKILLLENS_HOSTED="1",
            RENDER_EXTERNAL_URL="https://skilllens-test.onrender.com",
            SKILLLENS_APP_KEY="x" * 32,
            DATABASE_URL="postgresql://demo:example@ep-example-123.ap-southeast-1.aws.neon.tech/demo?sslmode=require&channel_binding=require",
        ),
        patch(
            "sqlalchemy.engine.Engine.connect",
            side_effect=AssertionError("Unexpected connection"),
        ),
    ):
        check()

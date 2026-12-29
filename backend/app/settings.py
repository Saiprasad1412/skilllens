import os
import re

import certifi
from sqlalchemy.engine import make_url
from sqlalchemy.exc import ArgumentError


def hosted_database(value, key):
    try:
        url = make_url(value)
    except (ArgumentError, ValueError):
        raise RuntimeError("Invalid hosted database URL") from None
    host = url.host or ""
    neon = re.fullmatch(
        r"ep-[a-z0-9-]{1,59}[a-z0-9](?:\.[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?)+\.neon\.tech",
        host,
    )
    render = re.fullmatch(r"dpg-[a-z0-9-]+(?:\.[a-z0-9.-]+\.render\.com)?", host)
    query = url.query
    if (
        url.drivername not in {"postgres", "postgresql", "postgresql+psycopg"}
        or not (neon or render)
        or not url.database
        or "=" in url.database
        or "/" in url.database
        or not url.password
        or len(key) < 32
        or query.keys()
        - ({"sslmode", "channel_binding", "sslrootcert"} if neon else {"sslmode"})
        or any(not isinstance(v, str) for v in query.values())
    ):
        raise RuntimeError("Expected dedicated hosted Postgres and a private app key")
    if neon:
        if (
            not url.username
            or url.port not in (None, 5432)
            or query.get("sslmode", "verify-full") not in ("require", "verify-full")
            or query.get("sslrootcert", "system") != "system"
            or query.get("channel_binding", "require") not in ("require", "prefer")
        ):
            raise RuntimeError("Invalid Neon connection settings")
        url = url.update_query_dict(
            {
                "sslmode": "verify-full",
                "sslrootcert": certifi.where(),
                "channel_binding": query.get("channel_binding", "require"),
            }
        )
    return url.set(drivername="postgresql+psycopg")


hosted = os.getenv("SKILLLENS_HOSTED") == "1"
origin = "http://127.0.0.1:3200"
hosts = ["127.0.0.1", "testserver"]
database = None
if hosted:
    origin = os.environ["RENDER_EXTERNAL_URL"].removesuffix("/")
    if not re.fullmatch(
        r"https://[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.onrender\.com", origin
    ):
        raise RuntimeError("Expected the Render HTTPS service URL")
    hosts = [origin[8:]]
    if os.getenv("DATABASE_URL"):
        database = hosted_database(
            os.environ["DATABASE_URL"], os.getenv("SKILLLENS_APP_KEY", "")
        )

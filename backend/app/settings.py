import os
import re

from sqlalchemy.engine import make_url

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
        url = make_url(os.environ["DATABASE_URL"])
        if (
            url.drivername not in {"postgres", "postgresql", "postgresql+psycopg"}
            or not re.fullmatch(
                r"dpg-[a-z0-9-]+(?:\.[a-z0-9.-]+\.render\.com)?", url.host or ""
            )
            or url.query.keys() - {"sslmode"}
            or not url.database
            or not url.password
            or len(os.getenv("SKILLLENS_APP_KEY", "")) < 32
        ):
            raise RuntimeError(
                "Expected dedicated Render Postgres and a private app key"
            )
        database = url.set(drivername="postgresql+psycopg")

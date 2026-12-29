import hashlib
import json
import secrets
from pathlib import Path

from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError
from fastapi import APIRouter, HTTPException, Request, Response
from pydantic import BaseModel, Field
from sqlalchemy import create_engine, text

router = APIRouter(prefix="/api/v1")
key = Path(".local/appkey")
engine = (
    create_engine(
        "postgresql+psycopg://skilllens:"
        + key.read_text().strip()
        + "@127.0.0.1:55432/skilllens",
        hide_parameters=True,
        connect_args={"connect_timeout": 3},
    )
    if key.exists()
    else None
)
hasher = PasswordHasher()
cookie = "skilllens_session"


class Credentials(BaseModel):
    email: str = Field(max_length=254, pattern=r"^[^\s@]+@[^\s@]+\.[^\s@]+$")
    password: str = Field(min_length=12, max_length=128)


def digest(token):
    return hashlib.sha256(token.encode()).hexdigest()


def session(request):
    return digest(request.cookies.get(cookie, ""))


def db():
    if engine is None:
        raise HTTPException(503, "Accounts are offline.")
    return engine.begin()


def current(c, request):
    user = c.execute(
        text("""select u.id,email from users u join sessions s on u.id=s.owner_id
        where digest=:digest and expires>now()"""),
        dict(digest=session(request)),
    ).first()
    if not user:
        raise HTTPException(401, "Sign in first.")
    return user


@router.post("/register")
def register(data: Credentials):
    with db() as c:
        row = c.execute(
            text("""insert into users(email,password_hash) values(:email,:pw)
            on conflict do nothing returning id"""),
            dict(email=data.email.lower(), pw=hasher.hash(data.password)),
        ).first()
        if not row:
            raise HTTPException(409, "Unable to register this address.")
    return {"created": True}


@router.post("/login")
def login(data: Credentials, response: Response, request: Request):
    with db() as c:
        row = c.execute(
            text("select id,password_hash from users where email=:email"),
            dict(email=data.email.lower()),
        ).first()
        try:
            if not row or not hasher.verify(row.password_hash, data.password):
                raise VerifyMismatchError()
        except VerifyMismatchError:
            raise HTTPException(401, "Invalid email or password.")
        token = secrets.token_urlsafe(32)
        c.execute(
            text("delete from sessions where expires<=now() or digest=:d"),
            dict(d=session(request)),
        )
        c.execute(
            text("insert into sessions(digest,owner_id) values(:d,:u)"),
            dict(d=digest(token), u=row.id),
        )
    response.set_cookie(
        cookie, token, max_age=28800, httponly=True, samesite="strict", path="/api/v1"
    )
    return {"email": data.email.lower()}


@router.delete("/logout")
def logout(request: Request, response: Response):
    with db() as c:
        c.execute(
            text("delete from sessions where digest=:d"), dict(d=session(request))
        )
    response.delete_cookie(cookie, path="/api/v1")
    return {"deleted": True}


@router.get("/me")
def me(request: Request):
    with db() as c:
        return {"email": current(c, request).email}


@router.delete("/me")
def remove(request: Request, response: Response):
    with db() as c:
        c.execute(text("delete from users where id=:u"), dict(u=current(c, request).id))
    response.delete_cookie(cookie, path="/api/v1")
    return {"deleted": True}


def save(request, result, job):
    with db() as c:
        owner = current(c, request).id
        payload = {
            k: v
            for k, v in result.items()
            if k not in ("sections", "text", "pdf", "details")
        }
        c.execute(
            text("""insert into analyses(owner_id,label,job,findings)
            values(:u,:label,:job,cast(:payload as jsonb))"""),
            dict(
                u=owner,
                label=result["mode"].title() + " review",
                job=job,
                payload=json.dumps(payload),
            ),
        )


@router.get("/history")
def history(request: Request, before: int = 2**63 - 1):
    with db() as c:
        return [
            dict(r)
            for r in c.execute(
                text("""select id,label,job,findings,created_at from analyses
            where owner_id=:u and id<:before order by id desc limit 30"""),
                dict(u=current(c, request).id, before=before),
            ).mappings()
        ]


@router.delete("/history/{item}")
def delete(item: int, request: Request):
    with db() as c:
        if not c.execute(
            text("delete from analyses where owner_id=:u and id=:i"),
            dict(u=current(c, request).id, i=item),
        ).rowcount:
            raise HTTPException(404, "Review not found.")
    return {"deleted": True}

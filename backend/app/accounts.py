import hashlib
import hmac
import json
import os
import secrets
from pathlib import Path
from urllib.parse import unquote

from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError
from fastapi import APIRouter, HTTPException, Query, Request, Response
from pydantic import BaseModel, Field
from sqlalchemy import create_engine, text

from .settings import database, hosted

router = APIRouter(prefix="/api/v1")
key = Path(".local/appkey")
engine = (
    create_engine(
        database
        if hosted
        else "postgresql+psycopg://skilllens:"
        + key.read_text().strip()
        + "@127.0.0.1:55434/skilllens",
        hide_parameters=True,
        connect_args={"connect_timeout": 15 if hosted else 3},
        **(
            {
                "pool_pre_ping": True,
                "pool_timeout": 5,
                "pool_size": 2,
                "max_overflow": 0,
            }
            if hosted
            else {}
        ),
    )
    if (database is not None if hosted else key.exists())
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
        text("""select u.id,email,display_name from users u join sessions s on u.id=s.owner_id
        where digest=:digest and expires>now()"""),
        {"digest": session(request)},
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
            {"email": data.email.lower(), "pw": hasher.hash(data.password)},
        ).first()
        if not row:
            raise HTTPException(409, "Unable to register this address.")
    return {"created": True}


@router.post("/login")
def login(data: Credentials, response: Response, request: Request):
    with db() as c:
        row = c.execute(
            text("select id,password_hash from users where email=:email for update"),
            {"email": data.email.lower()},
        ).first()
        try:
            if not row or not hasher.verify(row.password_hash, data.password):
                raise VerifyMismatchError()
        except VerifyMismatchError:
            raise HTTPException(401, "Invalid email or password.")
        token = secrets.token_urlsafe(32)
        c.execute(
            text("delete from sessions where expires<=now() or digest=:d"),
            {"d": session(request)},
        )
        c.execute(
            text("insert into sessions(digest,owner_id) values(:d,:u)"),
            {"d": digest(token), "u": row.id},
        )
    response.set_cookie(
        cookie,
        token,
        max_age=28800,
        httponly=True,
        samesite="strict",
        secure=hosted,
        path="/api/v1",
    )
    return {"email": data.email.lower()}


class PasswordChange(BaseModel):
    current_password: str = Field(min_length=12, max_length=128)
    new_password: str = Field(min_length=12, max_length=128)


@router.post("/password")
def change_password(data: PasswordChange, request: Request, response: Response):
    with db() as c:
        owner = current(c, request).id
        params = {"u": owner}
        # Serialize with login before revoking all sessions.
        old = c.execute(
            text("select password_hash from users where id=:u for update"), params
        ).scalar_one_or_none()
        if not old or current(c, request).id != owner:
            raise HTTPException(401, "Sign in first.")
        try:
            hasher.verify(old, data.current_password)
        except VerifyMismatchError:
            raise HTTPException(403, "Incorrect current password.")
        if data.current_password == data.new_password:
            raise HTTPException(422, "Choose a different password.")
        c.execute(
            text(
                "update users set password_hash=:pw,reset_digest=null,reset_until=null where id=:u"
            ),
            {**params, "pw": hasher.hash(data.new_password)},
        )
        c.execute(text("delete from sessions where owner_id=:u"), params)
    response.delete_cookie(cookie, secure=hosted, path="/api/v1")
    return {"changed": True}


@router.get("/history/{item}/job")
def saved_job(item: int, request: Request):
    with db() as c:
        job = c.execute(
            text("select job from analyses where owner_id=:u and id=:i"),
            {"u": current(c, request).id, "i": item},
        ).scalar_one_or_none()
        if not job:
            raise HTTPException(404, "Job description unavailable.")
        return {"job": job}


@router.delete("/logout")
def logout(request: Request, response: Response):
    with db() as c:
        c.execute(text("delete from sessions where digest=:d"), {"d": session(request)})
    response.delete_cookie(cookie, secure=hosted, path="/api/v1")
    return {"deleted": True}


@router.get("/me")
def me(request: Request):
    with db() as c:
        user = current(c, request)
        return {"email": user.email, "display_name": user.display_name}


@router.delete("/me")
def remove(request: Request, response: Response):
    with db() as c:
        c.execute(text("delete from users where id=:u"), {"u": current(c, request).id})
    response.delete_cookie(cookie, secure=hosted, path="/api/v1")
    return {"deleted": True}


class Profile(BaseModel):
    display_name: str = Field(max_length=60)


class Rename(BaseModel):
    label: str = Field(max_length=100)


def clean(value, maximum, optional=False):
    value = value.strip()
    if (not optional and not value) or not value.isprintable() or len(value) > maximum:
        raise HTTPException(422, "Check the name and length.")
    return value


@router.post("/me")
def profile(data: Profile, request: Request):
    with db() as c:
        name = clean(data.display_name, 60, optional=True)
        c.execute(
            text("update users set display_name=:name where id=:u"),
            {"u": current(c, request).id, "name": name},
        )
        return {"display_name": name}


@router.post("/history/{item}")
def rename(item: int, data: Rename, request: Request):
    with db() as c:
        label = clean(data.label, 100)
        if not c.execute(
            text("update analyses set label=:label where owner_id=:u and id=:i"),
            {"u": current(c, request).id, "i": item, "label": label},
        ).rowcount:
            raise HTTPException(404, "Review not found.")
        return {"label": label}


@router.get("/resumes")
def resumes(request: Request):
    with db() as c:
        return (
            c.execute(
                text("""
            select r.id,r.name,max(v.number) as latest from resumes r
            join resume_versions v on v.resume_id=r.id
            where r.owner_id=:u group by r.id order by r.name
        """),
                {"u": current(c, request).id},
            )
            .mappings()
            .all()
        )


@router.delete("/resumes/{item}")
def forget(item: int, request: Request):
    with db() as c:
        if not c.execute(
            text("delete from resumes where owner_id=:u and id=:i"),
            {"u": current(c, request).id, "i": item},
        ).rowcount:
            raise HTTPException(404, "Resume not found.")
    return {"deleted": True}


@router.delete("/history")
def clear_history(request: Request):
    with db() as c:
        params = {"u": current(c, request).id}
        c.execute(text("delete from analyses where owner_id=:u"), params)
        c.execute(text("delete from resumes where owner_id=:u"), params)
    return {"deleted": True}


def track(c, owner, name, document):
    # The upsert locks this series until commit, serializing version allocation.
    series = c.execute(
        text("""
        insert into resumes(owner_id,name) values(:u,:name)
        on conflict(owner_id,name) do update set name=excluded.name returning id
    """),
        {"u": owner, "name": clean(unquote(name), 60)},
    ).scalar_one()
    mac = hmac.new(
        os.environ["SKILLLENS_APP_KEY"].encode() if hosted else key.read_bytes(),
        f"resume:{owner}:{series}:".encode(),
        "sha256",
    )
    mac.update(document)
    return c.execute(
        text("""
        insert into resume_versions(owner_id,resume_id,number,fingerprint)
        select :u,:r,coalesce(max(number),0)+1,:fp from resume_versions where resume_id=:r
        on conflict(resume_id,fingerprint) do update set fingerprint=excluded.fingerprint
        returning id
    """),
        {"u": owner, "r": series, "fp": mac.digest()},
    ).scalar_one()


def save(request, result, job, document):
    with db() as c:
        owner = current(c, request).id
        name = request.headers.get("X-Resume-Name")
        version = track(c, owner, name, document) if name is not None else None
        payload = {
            k: v
            for k, v in result.items()
            if k
            in (
                "score",
                "version",
                "mode",
                "categories",
                "skills",
                "skillEvidence",
                "matched",
                "required",
                "preferred",
                "excluded",
            )
        }
        c.execute(
            text("""insert into analyses(owner_id,label,job,findings,version_id)
            values(:u,:label,:job,cast(:payload as jsonb),:version)"""),
            {
                "u": owner,
                "label": result["mode"].title() + " review",
                "job": job,
                "payload": json.dumps(payload),
                "version": version,
            },
        )


@router.get("/history")
def history(
    request: Request,
    before: int = Query(2**63 - 1, gt=0, le=2**63 - 1),
    q: str = Query("", max_length=100),
    limit: int = Query(30, ge=1, le=30),
):
    with db() as c:
        return [
            dict(r)
            for r in c.execute(
                text("""select a.id,label,job,findings,a.created_at,
                    r.name as resume_name,v.number as resume_version,v.id as version_id
                from analyses a left join resume_versions v on v.id=a.version_id
                left join resumes r on r.id=v.resume_id
                where a.owner_id=:u and a.id<:before and
                strpos(lower(concat_ws(chr(10),label,job,r.name)),lower(:q))>0
                order by a.id desc limit :limit"""),
                {
                    "u": current(c, request).id,
                    "before": before,
                    "q": clean(q, 100, optional=True),
                    "limit": limit,
                },
            ).mappings()
        ]


@router.delete("/history/{item}")
def delete(item: int, request: Request):
    with db() as c:
        if not c.execute(
            text("delete from analyses where owner_id=:u and id=:i"),
            {"u": current(c, request).id, "i": item},
        ).rowcount:
            raise HTTPException(404, "Review not found.")
    return {"deleted": True}

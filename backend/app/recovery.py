"""Single-process loopback development only. Source recovery-dev.ps1 first."""

import os
import secrets
import time
from collections import deque
from pathlib import Path
from threading import Lock

from argon2.exceptions import VerifyMismatchError
from fastapi import APIRouter, HTTPException, Response
from pydantic import BaseModel, Field
from sqlalchemy import text

from .accounts import cookie, db, digest, hasher

router = APIRouter(prefix="/api/v1/recovery")
mailbox = Path(".local/recovery")
lock = Lock()
attempts = deque()


class Address(BaseModel):
    email: str = Field(max_length=254, pattern=r"^[^\s@]+@[^\s@]+\.[^\s@]+$")


class Reset(BaseModel):
    token: str = Field(min_length=1, max_length=128)
    password: str = Field(min_length=12, max_length=128)


def guard(action, address=None):
    if os.getenv("SKILLLENS_DEV_RECOVERY") != "1" or not mailbox.is_dir():
        raise HTTPException(404, "Local development recovery is disabled.")
    with lock:
        now = time.monotonic()
        while attempts and attempts[0][0] <= now - 600:
            attempts.popleft()
        keys = [key for _, kind, key in attempts if kind == action]
        if len(keys) >= 10 or (address and keys.count(address) >= 3):
            raise HTTPException(429, "Try again in ten minutes.")
        attempts.append((now, action, address))


@router.post("/request")
def issue(data: Address):
    email = data.email.lower()
    address = digest(email)
    guard("issue", address)
    token = secrets.token_urlsafe(32)
    with db() as c:
        owner = c.execute(
            text("""
            update users set reset_digest=:d, reset_until=clock_timestamp()+interval '10 minutes'
            where email=:email and email like '%@example.test' returning id
        """),
            {"email": email, "d": digest(token)},
        ).scalar()
        if owner:
            target = mailbox / address
            try:
                target.unlink(missing_ok=True)
                with target.open("x", encoding="ascii") as message:
                    message.write(token)
            except OSError:
                raise HTTPException(503, "Local mailbox unavailable.") from None
    return {"accepted": True}


@router.post("/reset")
def reset(data: Reset, response: Response):
    guard("reset")
    with db() as c:
        row = c.execute(
            text("""
            select id,password_hash from users
            where reset_digest=:d and reset_until>clock_timestamp() for update
        """),
            {"d": digest(data.token)},
        ).first()
        if not row:
            raise HTTPException(400, "Invalid or expired code.")
        try:
            hasher.verify(row.password_hash, data.password)
        except VerifyMismatchError:
            pass
        else:
            raise HTTPException(422, "Choose a different password.")
        c.execute(
            text("""
            update users set password_hash=:pw,reset_digest=null,reset_until=null where id=:u
        """),
            {"pw": hasher.hash(data.password), "u": row.id},
        )
        c.execute(text("delete from sessions where owner_id=:u"), {"u": row.id})
    response.delete_cookie(cookie, path="/api/v1")
    return {"changed": True}

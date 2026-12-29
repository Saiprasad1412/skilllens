import asyncio
import json
import os
import re
import sys
import time
from collections import deque
from typing import Literal

from fastapi import FastAPI, Header, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy.exc import SQLAlchemyError
from starlette.concurrency import run_in_threadpool
from starlette.middleware.trustedhost import TrustedHostMiddleware

from .accounts import router, save, session
from .jobs import router as jobs_router
from .progress import active, labels, process
from .settings import database, hosted, hosts, origin

app = FastAPI(
    title="SkillLens",
    docs_url=None,
    redoc_url=None,
    openapi_url=None if hosted else "/openapi.json",
)

app.include_router(router)
if not hosted:
    from .recovery import router as recovery_router

    app.include_router(recovery_router)
app.include_router(jobs_router)


@app.exception_handler(SQLAlchemyError)
async def database_error(request, exc):
    return JSONResponse({"detail": "Database unavailable."}, 503)


@app.exception_handler(RequestValidationError)
async def invalid_input(request, exc):
    if request.url.path.startswith("/api/v1/jobs"):
        return JSONResponse({"detail": "Check title, description and version."}, 422)
    return JSONResponse(
        {"detail": "Invalid input. Check email and password (12–128 characters)."}, 422
    )


if not hosted:
    app.add_middleware(
        CORSMiddleware,
        allow_origins=[origin],
        allow_credentials=True,
        allow_methods=["GET", "POST", "DELETE"],
        allow_headers=[
            "X-Resume-Name",
            "X-Progress-ID",
            "X-Job-Bytes",
            "X-SkillLens",
            "Content-Type",
        ],
    )
app.add_middleware(TrustedHostMiddleware, allowed_hosts=hosts, www_redirect=False)
slots = asyncio.Semaphore(1 if hosted else 2)
calls = deque()
LIMIT = 10 * 1024**2


@app.middleware("http")
async def guard(request, call_next):

    if (hosted or request.method != "OPTIONS") and request.headers.get(
        "origin", origin
    ) != origin:
        return JSONResponse({"detail": "Invalid origin"}, 403)
    if hosted and request.method not in ("GET", "HEAD", "OPTIONS"):
        if request.headers.getlist("origin") != [origin]:
            return JSONResponse({"detail": "Invalid origin"}, 403)
        if request.url.path.startswith("/api/v1/analyze/") and request.headers.get(
            "X-SkillLens"
        ) not in ("guest", "save"):
            return JSONResponse({"detail": "Missing request header"}, 403)
    if hosted and request.method == "HEAD":
        return await call_next(request)
    if request.method not in ("GET", "OPTIONS"):
        if not request.url.path.startswith("/api/v1/analyze/"):
            if request.headers.get("X-SkillLens") != "1":
                return JSONResponse({"detail": "Missing request header"}, 403)
            if request.method == "POST":
                size = request.headers.get("content-length", "")
                maximum = (
                    40000
                    if re.fullmatch(r"/api/v1/jobs(?:/[0-9]+)?", request.url.path)
                    else 4096
                )
                if (
                    (
                        hosted
                        and (
                            "transfer-encoding" in request.headers
                            or len(request.headers.getlist("content-length")) != 1
                        )
                    )
                    or not size.isascii()
                    or not size.isdigit()
                    or len(size) > 5
                    or int(size) > maximum
                ):
                    return JSONResponse({"detail": "Invalid body size"}, 413)
        now = time.monotonic()
        while calls and calls[0] < now - 60:
            calls.popleft()
        if len(calls) >= 30:
            return JSONResponse({"detail": "Try again in one minute."}, 429)
        calls.append(now)
    response = await call_next(request)
    response.headers["Cache-Control"] = "no-store"
    return response


@app.get("/api/v1/progress/{token}")
async def progress(token: str, request: Request):
    return {"stage": active.get((session(request), token))}


async def duty_hint(result, job, executable, env, receive):
    from .semantic import evidence

    fallback = (
        "Semantic duty hint unavailable. Lexical review only (unscored duty hints)."
    )
    if hosted or os.getenv("SKILLLENS_MINILM") == "0":
        return fallback
    sections = result["sections"]
    work = evidence(
        "\n".join(
            sections.get(k, "") for k in ("Experience", "Projects", "Achievements")
        ),
        8,
    )
    requested = evidence(job, 4)
    if not work or not requested:
        return fallback
    try:
        proc = await asyncio.create_subprocess_exec(
            executable,
            "-m",
            "backend.app.semantic",
            env=env,
            stdin=asyncio.subprocess.PIPE,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
        )
        output = await process(
            proc, json.dumps([work, requested]).encode(), None, receive, timeout=5
        )
        hint = json.loads(output)
        if isinstance(hint, str) and hint.startswith("Semantic duty hint (unscored)"):
            return hint
    except HTTPException as exc:
        if exc.status_code != 422:
            raise
    except (OSError, ValueError, MemoryError):
        pass
    return fallback


@app.post("/api/v1/analyze/{kind}")
async def analyze(
    request: Request,
    kind: Literal["pdf", "docx"],
    x_progress_id: str | None = Header(None, pattern=r"^[a-f0-9-]{36}$"),
    x_job_bytes: int = Header(0, ge=0, le=24000),
):
    """Raw UTF-8 job description followed by document bytes. X-Job-Bytes specifies prefix size."""
    if hosted and database is None and request.headers.get("X-SkillLens") == "save":
        raise HTTPException(
            503, "Saving disabled. Uncheck Save review for guest analysis."
        )
    if slots.locked():
        raise HTTPException(429, "Busy. Retry shortly.")
    async with slots:
        data = bytearray()
        try:
            async with asyncio.timeout(15):
                async for chunk in request.stream():
                    if len(data) + len(chunk) > LIMIT + x_job_bytes:
                        raise HTTPException(413, "Maximum upload is 10 MB.")
                    data.extend(chunk)
        except TimeoutError:
            raise HTTPException(408, "Upload timed out.")
        if len(data) <= x_job_bytes:
            raise HTTPException(422, "Empty file.")
        key = (session(request), x_progress_id) if x_progress_id else None
        if key in active:
            raise HTTPException(409, "Use a fresh progress identifier.")
        if key:
            active[key] = labels["start"]
        try:
            executable, env = sys.executable, None
            if sys.platform == "win32" and sys.prefix != sys.base_prefix:
                # Bypass the venv redirector so kill() targets the actual worker.
                executable = sys._base_executable
                env = {**os.environ, "__PYVENV_LAUNCHER__": sys.executable}
            if hosted:
                env = {
                    k: v
                    for k, v in (env or os.environ).items()
                    if k
                    in {
                        "PATH",
                        "SystemRoot",
                        "SYSTEMROOT",
                        "TEMP",
                        "TMP",
                        "__PYVENV_LAUNCHER__",
                        "PYTHONDONTWRITEBYTECODE",
                        "LANG",
                        "SKILLLENS_HOSTED",
                    }
                }
            proc = await asyncio.create_subprocess_exec(
                executable,
                "-m",
                "backend.app.worker",
                kind,
                str(x_job_bytes),
                env=env,
                stdin=asyncio.subprocess.PIPE,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
            )
        except OSError:
            active.pop(key, None)
            raise HTTPException(503, "Document reader unavailable.") from None
        except BaseException:
            active.pop(key, None)
            raise
        try:
            output = await process(proc, bytes(data), key, request.receive)
        except (BrokenPipeError, ConnectionResetError):
            raise HTTPException(422, "Document reader closed unexpectedly.")
        except TimeoutError:
            raise HTTPException(422, "Document took too long to read.")
        finally:
            active.pop(key, None)
        try:
            result = json.loads(output.splitlines()[-1])
        except (ValueError, IndexError):
            raise HTTPException(422, "Unable to process file.")
        if "error" in result:
            raise HTTPException(422, result["error"])
        if request.headers.get("X-SkillLens") == "save":
            await run_in_threadpool(
                save,
                request,
                result,
                bytes(data[:x_job_bytes]).decode(),
                memoryview(data)[x_job_bytes:],
            )
        if result.get("mode") == "job":
            result["dutyHint"] = await duty_hint(
                result,
                bytes(data[:x_job_bytes]).decode(),
                executable,
                env,
                request.receive,
            )
        return result


@app.get("/healthz")
async def health():
    return {"status": "ok"}


if hosted:
    from pathlib import Path

    @app.get("/api/v1/capabilities")
    async def capabilities():
        return {"accounts": database is not None}

    account_slot = asyncio.Semaphore(1)

    @app.middleware("http")
    async def public_guard(request, call_next):
        path = request.url.path
        if request.headers.getlist("host") != hosts:
            response = JSONResponse({"detail": "Invalid host"}, 400)
        elif (
            path.startswith("/api/")
            and path != "/api/v1/capabilities"
            and not path.startswith(("/api/v1/analyze/", "/api/v1/progress/"))
        ):
            if database is None:
                response = JSONResponse(
                    {"detail": "Guest demo only. Accounts and saving are disabled."},
                    503,
                )
            elif account_slot.locked():
                response = JSONResponse({"detail": "Busy. Retry shortly."}, 429)
            else:
                async with account_slot:
                    response = await call_next(request)
        else:
            response = await call_next(request)
        response.headers.update(
            {
                "Cache-Control": "no-store",
                "X-Content-Type-Options": "nosniff",
                "Referrer-Policy": "no-referrer",
                "Strict-Transport-Security": "max-age=31536000",
                "Content-Security-Policy": "default-src 'self'; script-src 'self' 'unsafe-inline'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; frame-ancestors 'none'; base-uri 'none'; object-src 'none'; form-action 'self'",
            }
        )
        return response

    class Export(StaticFiles):
        async def get_response(self, path, scope):
            if path in {"account", "jobs", "privacy", "terms", "about"}:
                path += ".html"
            if path == ".":
                path = "index.html"
            return await super().get_response(path, scope)

    app.mount("/", Export(directory=Path("frontend/out")))

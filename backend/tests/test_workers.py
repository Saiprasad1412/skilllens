import asyncio
import time
from uuid import uuid4

import pytest
from fastapi import HTTPException, Request

from backend.app import main


def upload(queue):
    queue.put_nowait({"type": "http.request", "body": b"synthetic", "more_body": False})
    request = Request({"type": "http", "headers": []}, queue.get)
    return main.analyze(request, "pdf", str(uuid4()), 0)


def test_capacity_disconnect_and_cancel(monkeypatch):
    spawn = asyncio.create_subprocess_exec
    children = []

    async def slow(*args, **kwargs):
        child = await spawn(args[0], "-c", "import time; time.sleep(30)", **kwargs)
        children.append(child)
        return child

    monkeypatch.setattr(asyncio, "create_subprocess_exec", slow)

    async def scenario():
        q = asyncio.Queue()
        a = asyncio.create_task(upload(q))
        b = asyncio.create_task(upload(asyncio.Queue()))
        async with asyncio.timeout(5):
            while len(children) < 2:
                await asyncio.sleep(0.01)
        assert len(main.active) == 2
        with pytest.raises(HTTPException) as busy:
            await upload(asyncio.Queue())
        assert busy.value.status_code == 429
        start = time.monotonic()
        q.put_nowait({"type": "http.disconnect"})
        b.cancel()
        with pytest.raises(asyncio.CancelledError):
            await b
        with pytest.raises(HTTPException) as dropped:
            await a
        assert time.monotonic() - start < 5
        assert dropped.value.status_code == 499
        assert all(child.returncode is not None for child in children)
        assert not main.active and not main.slots.locked()

    asyncio.run(scenario())


@pytest.mark.parametrize(
    ("failure", "status"),
    [("spawn", 503), ("timeout", 422), ("exit", 422), ("invalid", 422)],
)
def test_failure_cleanup(monkeypatch, failure, status):
    spawn = asyncio.create_subprocess_exec
    children = []

    async def fail(*args, **kwargs):
        if failure == "spawn":
            raise OSError
        code = {
            "timeout": "import time; time.sleep(30)",
            "exit": "print('{}'); exit(1)",
            "invalid": "print('bad')",
        }[failure]
        child = await spawn(args[0], "-c", code, **kwargs)
        children.append(child)
        return child

    monkeypatch.setattr(asyncio, "create_subprocess_exec", fail)
    if failure == "timeout":
        process = main.process
        monkeypatch.setattr(main, "process", lambda *args: process(*args, timeout=0.05))
    with pytest.raises(HTTPException) as error:
        asyncio.run(upload(asyncio.Queue()))
    assert error.value.status_code == status
    assert all(child.returncode is not None for child in children)
    assert not main.active and not main.slots.locked()

"""Transient status labels only, discarded with the request."""

import asyncio
from contextlib import suppress

from fastapi import HTTPException

labels = {
    "start": "Starting local document reader",
    "extract": "Extracting document text",
    "parse": "Identifying sections",
    "skills": "Recognizing skills",
    "score": "Matching evidence and calculating scores",
    "report": "Creating PDF report",
}
active: dict[tuple[str, str], str] = {}


def emit(stage):
    import sys

    print(stage, file=sys.stderr, flush=True)


async def watch(pipe, token):
    while line := await pipe.readline():
        stage = line.strip().decode("ascii", errors="ignore")
        if token and stage in labels:
            active[token] = labels[stage]


async def exchange(proc, data):
    proc.stdin.write(data)
    await proc.stdin.drain()
    proc.stdin.close()
    output = await proc.stdout.read()
    if await proc.wait():
        raise HTTPException(422, "Document reader stopped unexpectedly.")
    return output


async def process(proc, data, token, receive, timeout=15):
    # The full upload has already been consumed. Only disconnect remains.
    reader = asyncio.create_task(exchange(proc, data))
    watcher = asyncio.create_task(watch(proc.stderr, token))
    disconnect = asyncio.create_task(receive())
    tasks = (reader, watcher, disconnect)
    try:
        async with asyncio.timeout(timeout):
            done, _ = await asyncio.wait(
                (reader, disconnect), return_when=asyncio.FIRST_COMPLETED
            )
            if disconnect in done:
                raise HTTPException(499, "Upload cancelled.")
            await watcher
            return reader.result()
    finally:
        if proc.returncode is None:
            with suppress(ProcessLookupError):
                proc.kill()
        for task in tasks:
            task.cancel()
        await asyncio.gather(*tasks, return_exceptions=True)
        # A full pipe can block wait() even after termination.
        await asyncio.gather(proc.stdout.read(), proc.stderr.read())
        await proc.wait()

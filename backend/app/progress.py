"""Transient status labels only, discarded with the request."""

import asyncio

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


async def process(proc, data, token):
    watcher = asyncio.create_task(watch(proc.stderr, token))
    try:
        async with asyncio.timeout(15):
            proc.stdin.write(data)
            await proc.stdin.drain()
            proc.stdin.close()
            output = await proc.stdout.read()
            await proc.wait()
            await watcher
            return output
    finally:
        watcher.cancel()
        await asyncio.gather(watcher, return_exceptions=True)
        if token:
            active.pop(token, None)

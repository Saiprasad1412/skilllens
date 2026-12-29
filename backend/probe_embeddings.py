"""Repeatable offline CPU smoke test on synthetic phrases under worker limits."""

import os
import time

from backend.app.limits import constrain
from backend.app.semantic import embed

if __name__ == "__main__":
    constrain()
    os.environ.update(
        TOKENIZERS_PARALLELISM="false", OPENBLAS_NUM_THREADS="1", OMP_NUM_THREADS="1"
    )
    start = time.monotonic()
    cpu = time.process_time()
    phrases = ["write software", "develop computer programs", "manage budgets"]
    vectors = embed(
        phrases + ["implement automated tests for production cloud services " * 3] * 9
    )
    print(vectors.shape, vectors[:3] @ vectors[0])
    print(
        "Elapsed seconds",
        round(time.monotonic() - start, 3),
        "CPU seconds",
        round(time.process_time() - cpu, 3),
    )

"""Offline feasibility check only. No user input, downloads or scoring."""

import hashlib
import time
from pathlib import Path

from backend.app.limits import constrain


def checked(filename, expected):
    path = Path(".cache") / filename
    if hashlib.sha256(path.read_bytes()).hexdigest() != expected:
        raise ValueError("Unexpected model artifact")
    return path


def main():
    constrain()
    import numpy as np
    import onnxruntime as ort

    vocab = (
        checked(
            "minilm-vocab.txt",
            "07eced375cec144d27c900241f3e339478dec958f92fddbc551f295c992038a3",
        )
        .read_text(encoding="utf8")
        .splitlines()
    )
    model = checked(
        "minilm-probe.onnx",
        "b941bf19f1f1283680f449fa6a7336bb5600bdcd5f84d10ddc5cd72218a0fd21",
    )
    options = ort.SessionOptions()
    options.intra_op_num_threads = 1
    session = ort.InferenceSession(
        str(model), options, providers=["CPUExecutionProvider"]
    )
    # Equal-length, whole vocabulary words only. No padding or subwords.
    sentences = [
        "write computer software",
        "develop computer programs",
        "cook fresh food",
    ]
    ids = np.array(
        [
            [101] + [vocab.index(w) for w in phrase.split()] + [102]
            for phrase in sentences
        ],
        dtype=np.int64,
    )
    inputs = {
        "input_ids": ids,
        "attention_mask": np.ones_like(ids),
        "token_type_ids": np.zeros_like(ids),
    }
    vectors = session.run(None, inputs)[0].mean(axis=1)
    vectors /= np.linalg.norm(vectors, axis=1, keepdims=True)
    print(vectors.shape, vectors @ vectors.T)


if __name__ == "__main__":
    start = time.monotonic()
    main()
    print("Elapsed seconds", round(time.monotonic() - start, 3))

"""Optional CPU-only duty comparison. No document text in model inputs."""

import hashlib
import json
import os
import re
import sys
from pathlib import Path

from .language import NEGATIVE, NOUNS, VERBS

CACHE = Path(__file__).resolve().parents[2] / ".cache"
MODEL = "b941bf19f1f1283680f449fa6a7336bb5600bdcd5f84d10ddc5cd72218a0fd21"
VOCAB = "07eced375cec144d27c900241f3e339478dec958f92fddbc551f295c992038a3"
ACTIONS = set(VERBS) | {
    "write",
    "wrote",
    "writing",
    "maintain",
    "maintained",
    "improve",
    "improved",
    "implement",
    "implemented",
    "deliver",
    "delivered",
    "prepare",
    "prepared",
    "produce",
    "produced",
    "monitor",
    "monitored",
    "optimize",
    "optimized",
}
OBJECTS = set(NOUNS) | {
    "software",
    "programs",
    "code",
    "tools",
    "tests",
    "infrastructure",
    "analytics",
    "data",
    "workflows",
    "processes",
    "platforms",
    "websites",
    "apps",
    "documentation",
    "forecasts",
}
WORDS = (
    ACTIONS
    | OBJECTS
    | {
        "for",
        "and",
        "using",
        "with",
        "in",
        "to",
        "from",
        "on",
        "of",
        "automated",
        "financial",
        "monthly",
        "web",
        "cloud",
        "sales",
        "customer",
        "backend",
        "python",
        "sql",
        "docker",
        "javascript",
        "react",
        "java",
        "excel",
        "aws",
        "kubernetes",
        "reporting",
        "machine",
        "learning",
        "rest",
        "operational",
        "production",
        "business",
    }
)


def evidence(text, limit):
    phrases = []
    for line in text[:12000].lower().splitlines():
        if (
            len(line) > 400
            or NEGATIVE.search(line)
            or re.search(r"@|://|www\.|\d{4}", line)
        ):
            continue
        for sentence in re.split(r"[.;!?]", line):
            words = re.findall(r"[a-z]+", sentence)
            start = next((i for i, w in enumerate(words) if w in ACTIONS), None)
            if start is None:
                continue
            kept = []
            for i, w in enumerate(words[start:], start):
                if w not in WORDS:
                    continue
                if w in {
                    "for",
                    "and",
                    "using",
                    "with",
                    "on",
                    "in",
                    "to",
                    "from",
                    "of",
                } and (i + 1 == len(words) or words[i + 1] not in WORDS):
                    continue
                kept.append(w)
                if len(kept) == 24:
                    break
            if not OBJECTS.intersection(kept):
                continue
            phrase = " ".join(kept)
            if phrase not in phrases:
                phrases.append(phrase)
            if len(phrases) == limit:
                return phrases
    return phrases


def checked(name, digest):
    with (CACHE / name).open("rb") as stream:
        data = stream.read(25000001)
    if len(data) > 25000000 or hashlib.sha256(data).hexdigest() != digest:
        raise ValueError("Invalid local artifact")
    return data


def tokenizer():
    from tokenizers import BertWordPieceTokenizer

    vocab = checked("minilm-vocab.txt", VOCAB).decode().splitlines()
    tok = BertWordPieceTokenizer({word: i for i, word in enumerate(vocab)})
    tok.enable_truncation(max_length=64)
    tok.enable_padding()
    return tok


def embed(sentences):
    import numpy as np
    import onnxruntime as ort

    tok = tokenizer()
    options = ort.SessionOptions()
    options.intra_op_num_threads = options.inter_op_num_threads = 1
    session = ort.InferenceSession(
        checked("minilm-probe.onnx", MODEL), options, providers=["CPUExecutionProvider"]
    )
    batches = []
    for i in range(0, len(sentences), 4):
        encoded = tok.encode_batch(sentences[i : i + 4])
        ids = np.array([e.ids for e in encoded], dtype=np.int64)
        mask = np.array([e.attention_mask for e in encoded], dtype=np.int64)
        hidden = session.run(
            None,
            {
                "input_ids": ids,
                "attention_mask": mask,
                "token_type_ids": np.zeros_like(ids),
            },
        )[0]
        pooled = (hidden * mask[:, :, None]).sum(axis=1) / mask.sum(
            axis=1, keepdims=True
        )
        norms = np.linalg.norm(pooled, axis=1, keepdims=True)
        if not np.isfinite(norms).all() or (norms <= 0).any():
            raise ValueError("Invalid output")
        batches.append(pooled / norms)
    return np.vstack(batches)


def compare(work, job):
    if (
        not 1 <= len(work) <= 8
        or not 1 <= len(job) <= 4
        or any(
            not isinstance(p, str) or len(p) > 400 or evidence(p, 1) != [p]
            for p in work + job
        )
    ):
        raise ValueError("Invalid evidence")
    vectors = embed(work + job)
    scores = vectors[: len(work)] @ vectors[len(work) :].T
    pairs = []
    for j, requested in enumerate(job):
        i = int(scores[:, j].argmax())
        pairs.append(
            f"Job '{requested}' / closest work '{work[i]}' (Cosine {scores[i, j].clip(-1, 1):.2f})"
        )
    return (
        "Semantic duty hint (unscored) - "
        + "; ".join(pairs)
        + ". Cosine reflects wording only, not proof of skills or experience."
    )


if __name__ == "__main__":
    from .limits import constrain

    constrain()
    os.environ.update(
        TOKENIZERS_PARALLELISM="false", OPENBLAS_NUM_THREADS="1", OMP_NUM_THREADS="1"
    )
    print(json.dumps(compare(*json.load(sys.stdin))))

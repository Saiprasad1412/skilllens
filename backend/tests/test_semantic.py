import asyncio
import time

import pymupdf
import pytest

from backend.app import main
from backend.app import semantic as sem
from backend.tests.test_core import post
from backend.tests.test_quality import scan

local = pytest.mark.skipif(
    not (sem.CACHE / "minilm-probe.onnx").exists(), reason="optional MiniLM"
)


def test_filter():
    from backend.app.language import duties

    assert not duties("Never built Python APIs")
    assert sem.evidence("Jane Smith developed Python APIs for women aged 35", 8) == [
        "developed python apis"
    ]
    assert not sem.evidence(
        "Never developed Python APIs\nBuilt apps without Python\nWrite code jane@test.invalid",
        8,
    )
    assert (
        len(sem.evidence("\n".join("Build " + w for w in sorted(sem.OBJECTS)), 8)) == 8
    )
    assert not sem.evidence("Build reports " + "x" * 500, 8)
    with pytest.raises(ValueError):
        sem.compare(["not writing code"], ["write code"])


def test_artifacts(tmp_path, monkeypatch):
    monkeypatch.setattr(sem, "CACHE", tmp_path)
    with pytest.raises(FileNotFoundError):
        sem.checked("model", sem.MODEL)
    (tmp_path / "model").write_bytes(b"invalid")
    with pytest.raises(ValueError):
        sem.checked("model", sem.MODEL)


@pytest.mark.parametrize("failure", [TimeoutError, MemoryError, OSError])
def test_resource_failure(monkeypatch, failure):
    async def fail(*args, **kwargs):
        raise failure

    monkeypatch.setattr(asyncio, "create_subprocess_exec", fail)
    result = {"sections": {"Projects": "Built Python APIs"}}
    assert "Lexical" in asyncio.run(
        main.duty_hint(result, "Develop APIs", None, None, None)
    )


@local
def test_wordpiece_and_cosine():
    tok = sem.tokenizer()
    assert tok.encode("Café, debugging APIs!").tokens == [
        "[CLS]",
        "cafe",
        ",",
        "de",
        "##bu",
        "##gging",
        "api",
        "##s",
        "!",
        "[SEP]",
    ]
    long = tok.encode("programs " * 100)
    assert len(long.ids) == 64 and long.ids[-1] == 102
    v = sem.embed(
        [
            "write software",
            "develop computer programs",
            "manage budgets",
            "implement automated tests for production cloud services",
            "write software",
        ]
    )
    assert v[0] @ v[1] > v[0] @ v[2]
    # Dynamic quantization varies slightly with other batch members.
    assert v[0] @ v[4] > 0.98


@local
def test_mixed(monkeypatch):
    from backend.app.parser import TESSDATA

    if not (TESSDATA / "eng.traineddata").exists():
        pytest.skip("optional OCR")
    with pymupdf.open(stream=scan(), filetype="pdf") as doc:
        doc.new_page().insert_text(
            (40, 80),
            "Projects\nManaged sales campaigns for local retail teams and clients.",
        )
        data = doc.tobytes()
    jd = b"Required: Python. Prepare monthly reports using Python."
    monkeypatch.setenv("SKILLLENS_MINILM", "1")
    start = time.monotonic()
    result = post(data, jd=jd).json()
    print("Mixed OCR + JD seconds", time.monotonic() - start, result.get("dutyHint"))
    assert "Cosine" in result["dutyHint"]
    assert "reports" in result["dutyHint"]
    monkeypatch.setenv("SKILLLENS_MINILM", "0")
    baseline = post(data, jd=jd).json()
    assert "Lexical" in baseline["dutyHint"]
    for key in ("score", "version", "categories", "excluded"):
        assert result[key] == baseline[key]


@local
def test_multiple_duties_and_hard_negatives():
    work = [
        "developed python apis",
        "managed financial budgets",
        "automated data pipelines",
    ]
    jobs = ["build python apis", "manage financial budgets", "test software"]
    v = sem.embed(work + jobs)
    scores = v[: len(work)] @ v[len(work) :].T
    assert scores[0, 0] > scores[1, 0]
    assert scores[1, 1] > scores[0, 1]
    hint = sem.compare(work, jobs)
    assert hint.count("(Cosine ") == len(jobs)
    assert all(f"Job '{j}'" in hint for j in jobs)

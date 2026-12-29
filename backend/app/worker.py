import json
import sys

from .parser import Invalid, extract
from .report import report
from .score import analyze

if __name__ == "__main__":
    try:
        from .details import details
        from .limits import constrain
        from .progress import emit

        constrain()
        raw = sys.stdin.buffer.read()
        offset = int(sys.argv[2])
        jd = raw[:offset].decode()
        emit("extract")
        text, warnings = extract(raw[offset:], sys.argv[1])
        result = analyze(text, warnings, jd, emit)
        result["details"] = details(result["sections"], text)
        emit("report")
        result["pdf"] = report(result)
    except Invalid as e:
        result = {"error": str(e)}
    except Exception:  # noqa: BLE001 - sanitize third-party parser errors at this subprocess boundary
        result = {
            "error": "Cannot read document. Check for corruption or password protection."
        }
    print(json.dumps(result))

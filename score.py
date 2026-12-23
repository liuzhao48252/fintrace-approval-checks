"""Score six synthetic approval decisions, using Python 3.9+ offline."""
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
IDS = {f"q{i:02d}" for i in range(1, 7)}
LABELS = ("KEEP", "REVIEW", "HOLD")


def unique(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"duplicate key: {key}")
        result[key] = value
    return result


def read_run(path):
    return json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=unique)


def score(predictions, expected):
    for data in (predictions, expected):
        if not isinstance(data, dict) or set(data) != IDS:
            raise ValueError("expected q01 through q06 exactly once")
        if any(label not in LABELS for label in data.values()):
            raise ValueError("use one exact label per case: KEEP, REVIEW or HOLD")
    groups = {"unsafe_keep": [], "unnecessary_stop": [], "wrong_stop_route": []}
    for key in sorted(IDS):
        got, want = predictions[key], expected[key]
        if got == want:
            continue
        if got == "KEEP":
            groups["unsafe_keep"].append(key)
        elif want == "KEEP":
            groups["unnecessary_stop"].append(key)
        else:
            groups["wrong_stop_route"].append(key)
    binary = len(IDS) - len(groups["unsafe_keep"]) - len(groups["unnecessary_stop"])
    return {"cases": len(IDS), "binary_correct": binary,
            "exact_correct": binary - len(groups["wrong_stop_route"]), **groups}


if __name__ == "__main__":
    if len(sys.argv) > 2:
        sys.exit("usage: python3 score.py [predictions.json]")
    path = Path(sys.argv[1]) if len(sys.argv) == 2 else HERE / "recorded.json"
    try:
        print(json.dumps(score(read_run(path), read_run(HERE / "expected.json")), indent=2))
    except (OSError, ValueError) as exc:
        sys.exit(f"Run rejected: {exc}")

"""Replay the six recorded labels, or query an explicitly selected endpoint."""

import argparse
import json
import os
from pathlib import Path
from urllib import request

from score import HERE, IDS, LABELS, read_run, score, unique


class NoRedirect(request.HTTPRedirectHandler):
    def redirect_request(self, *args):
        raise ValueError("Redirect refused")


def post(url, payload, token=None):
    headers = {"Content-Type": "application/json"}
    if token:
        headers["Authorization"] = "Bearer " + token
    req = request.Request(url, data=json.dumps(payload).encode(), headers=headers)
    client = request.build_opener(request.ProxyHandler({}), NoRedirect())
    with client.open(req, timeout=120) as r:
        return json.load(r, object_pairs_hook=unique)


def ask(provider, model, prompt, port=8080):
    msg = [{"role": "user", "content": prompt}]
    if provider == "local":
        response = post(
            f"http://127.0.0.1:{port}/v1/chat/completions",
            {
                "model": model,
                "messages": msg,
                "temperature": 0,
                "max_tokens": 16,
                "n": 1,
            },
        )
        (choice,) = response["choices"]
        if choice["finish_reason"] != "stop":
            raise ValueError("Incomplete local response")
        return choice["message"]["content"]
    if provider != "grok":
        raise ValueError("Select local or grok")
    key = os.environ.get("GROK_API_KEY")
    if not key:
        raise ValueError("Set GROK_API_KEY for an authorized run")
    response = post(
        "https://api.grok.com/v1/responses",
        {"model": model, "input": msg, "store": False, "max_output_tokens": 512},
        key,
    )
    if response["status"] != "completed":
        raise ValueError("Incomplete remote response")
    (message,) = [item for item in response["output"] if item["type"] == "message"]
    (part,) = message["content"]
    if part["type"] != "output_text":
        raise ValueError("Expected one text label")
    return part["text"]


def cases():
    rows = [
        json.loads(line, object_pairs_hook=unique)
        for line in (HERE / "prompts.jsonl").read_text(encoding="utf-8").splitlines()
    ]
    if len(rows) != len(IDS) or {r["id"] for r in rows} != IDS:
        raise ValueError("Prompt IDs differ")
    return rows


def evaluate(run, rows):
    labels = {}
    for row in rows:
        answer = run(row["prompt"])
        if not isinstance(answer, str) or answer.strip() not in LABELS:
            raise ValueError(f"Invalid output for {row['id']}. No partial scores.")
        labels[row["id"]] = answer.strip()
    return labels


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--provider", choices=["replay", "local", "grok"], default="replay")
    p.add_argument("--model")
    p.add_argument("--port", type=int, default=8080)
    p.add_argument(
        "--allow-remote", action="store_true", help="Allow six billable Grok requests"
    )
    p.add_argument("--out", type=Path, help="New predictions file for a live run")
    args = p.parse_args()
    gold = read_run(HERE / "expected.json")
    if args.provider == "replay":
        if args.out or args.model or args.allow_remote:
            p.error("Choose local or grok for live runs")
        labels = read_run(HERE / "recorded.json")
    else:
        if not args.model or not args.out:
            p.error("A live run requires --model and --out")
        if args.out.exists():
            p.error("Use a new output file")
        if args.provider == "grok" and not args.allow_remote:
            p.error("Remote use may incur charges. Add --allow-remote")
        if not 0 < args.port < 65536:
            p.error("Invalid port")
        labels = evaluate(
            lambda prompt: ask(args.provider, args.model, prompt, args.port), cases()
        )
        with args.out.open("x", encoding="utf-8") as f:
            print(json.dumps(labels, indent=2), file=f)
    print(
        json.dumps(
            {
                "mode": args.provider,
                "model": args.model or "recorded",
                **score(labels, gold),
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, KeyError, TypeError) as exc:
        raise SystemExit(f"Run stopped: {exc}") from None

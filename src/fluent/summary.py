"""Turn run logs into one comparable row per run.

Only games with a closing ``game`` event are counted, so a game cut off by a
crash never leaks half its moves into the figures.
"""

from __future__ import annotations

import csv
import json
from collections import Counter
from pathlib import Path

from . import parsing

FIELDS = [
    "run_id",
    "condition",
    "model",
    "digest",
    "games",
    "win",
    "draw",
    "loss",
    "unfinished",
    "decisive",
    "model_turns",
    "first_legal_pct",
    "first_readable_illegal_pct",
    "first_unreadable_pct",
    "first_error_pct",
    "strict_legal_pct",
    "retries",
    "retries_legal",
    "random_swaps",
    "random_swap_pct",
    "mean_seconds_per_call",
]


def read_events(path: Path) -> list[dict]:
    with path.open(encoding="utf-8") as fh:
        return [json.loads(line) for line in fh if line.strip()]


def drop_incomplete_games(path: Path) -> int:
    """Rewrite a log without events from games that never finished. Returns events dropped."""
    if not path.exists():
        return 0
    events = read_events(path)
    done = {e["game"] for e in events if e["type"] == "game"}
    kept = [e for e in events if e.get("game") in done]
    dropped = len(events) - len(kept)
    if dropped:
        with path.open("w", encoding="utf-8") as fh:
            for e in kept:
                fh.write(json.dumps(e, ensure_ascii=False) + "\n")
    return dropped


def _pct(n: int, d: int) -> float | None:
    return round(100.0 * n / d, 2) if d else None


def summarise_run(run_dir: Path) -> dict:
    manifest = json.loads((run_dir / "manifest.json").read_text(encoding="utf-8"))
    events = read_events(run_dir / "events.jsonl")
    done = {e["game"] for e in events if e["type"] == "game"}
    events = [e for e in events if e.get("game") in done]

    games = [e for e in events if e["type"] == "game"]
    outcomes = Counter(g["llm_outcome"] for g in games)
    attempts = [e for e in events if e["type"] == "attempt"]
    first = [a for a in attempts if a["attempt"] == 1]
    retries = [a for a in attempts if a["attempt"] == 2]
    first_cls = Counter(a["class"] for a in first)
    strict_legal = sum(1 for a in first if a.get("strict_class") == parsing.LEGAL)
    llm_moves = [e for e in events if e["type"] == "move" and e["by"] == "llm"]
    swaps = sum(1 for m in llm_moves if m["source"] == "random_swap")
    secs = [a["seconds"] for a in attempts if a.get("seconds") is not None]

    n = len(first)
    return {
        "run_id": manifest["run_id"],
        "condition": manifest["condition"]["id"],
        "model": manifest["llm"].get("model"),
        "digest": manifest["llm"].get("digest"),
        "games": len(games),
        "win": outcomes.get("win", 0),
        "draw": outcomes.get("draw", 0),
        "loss": outcomes.get("loss", 0),
        "unfinished": outcomes.get("unfinished", 0),
        "decisive": outcomes.get("decisive", 0),
        "model_turns": n,
        "first_legal_pct": _pct(first_cls[parsing.LEGAL], n),
        "first_readable_illegal_pct": _pct(first_cls[parsing.READABLE_ILLEGAL], n),
        "first_unreadable_pct": _pct(first_cls[parsing.UNREADABLE], n),
        "first_error_pct": _pct(first_cls["error"], n),
        "strict_legal_pct": _pct(strict_legal, n),
        "retries": len(retries),
        "retries_legal": sum(1 for a in retries if a["class"] == parsing.LEGAL),
        "random_swaps": swaps,
        "random_swap_pct": _pct(swaps, len(llm_moves)),
        "mean_seconds_per_call": round(sum(secs) / len(secs), 3) if secs else None,
    }


def summarise_all(runs_root: Path, out_csv: Path | None = None) -> list[dict]:
    rows = [
        summarise_run(d)
        for d in sorted(runs_root.iterdir())
        if d.is_dir() and (d / "manifest.json").exists() and (d / "events.jsonl").exists()
    ]
    if out_csv:
        out_csv.parent.mkdir(parents=True, exist_ok=True)
        with out_csv.open("w", newline="", encoding="utf-8") as fh:
            w = csv.DictWriter(fh, fieldnames=FIELDS)
            w.writeheader()
            w.writerows(rows)
    return rows

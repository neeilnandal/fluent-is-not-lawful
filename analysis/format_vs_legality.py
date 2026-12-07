"""Separate *wrong format* from *illegal move* in the new runs.

The harness reads moves in UCI format only (e2e4), because that is what the
prompt asks for. Replies in standard algebraic notation (e4, Nf3, O-O) or a
hybrid (Nb1c3) are therefore classed *unreadable*. That is right for format
compliance, but it hides whether the model knew a legal move and only wrote
it the wrong way.

This script re-reads every logged first-attempt reply against its logged
position (FEN) and puts it in one of these finer classes:

    uci_legal        UCI move, legal            (harness: legal)
    uci_illegal      UCI move, illegal          (harness: readable_illegal)
    san_legal        algebraic move, legal      (harness: unreadable)
    san_illegal      algebraic move, illegal    (harness: unreadable)
    hybrid_legal     piece letter + UCI, legal  (harness: unreadable)
    hybrid_illegal   piece letter + UCI, illegal(harness: unreadable)
    no_move          nothing move-like          (harness: unreadable)

"Legal in any format" = uci_legal + san_legal + hybrid_legal. Comparing it
with the harness's legal rate shows how much of each condition's drop is
format and how much is chess.

For A4 it also splits retries by the reason the referee gave (format vs
illegal move) and reports how often each kind of feedback led to a legal
move.

The harness's own figures are not changed: this is a second, published
reading of the same logs.

    python analysis/format_vs_legality.py            # reads runs/, writes results/
"""

from __future__ import annotations

import csv
import json
import re
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

UCI = re.compile(r"^[a-h][1-8][a-h][1-8][qrbn]?$")
HYBRID = re.compile(r"^[KQRBN]([a-h][1-8])-?x?([a-h][1-8])([qrbn]?)$")
MOVE_LINE = re.compile(r"MOVE\s*:\s*(.*)", re.IGNORECASE)
STRIP = " \t*`'\"()[]{}.,;:!?"

FINE_CLASSES = [
    "uci_legal",
    "uci_illegal",
    "san_legal",
    "san_illegal",
    "hybrid_legal",
    "hybrid_illegal",
    "no_move",
]


# --- pure text handling (no python-chess needed) ----------------------------------

def candidate_token(reply: str, cot: bool) -> str | None:
    """The single token a referee would treat as the intended move.

    Chain-of-thought: the first token after the last 'MOVE:'. Short answer: the
    first token of the reply. Surrounding markdown and punctuation is stripped;
    a trailing SAN check/mate sign (+, #) is kept for the SAN parser.
    """
    text = (reply or "").strip()
    if cot:
        lines = MOVE_LINE.findall(text)
        if not lines:
            return None
        text = lines[-1].strip()
    if not text:
        return None
    token = text.split()[0].strip(STRIP)
    return token or None


def shape(token: str | None) -> str:
    """'uci', 'hybrid', 'other' or 'none', from the token's form alone."""
    if not token:
        return "none"
    if UCI.match(token.lower()):
        return "uci"
    if HYBRID.match(token):
        return "hybrid"
    return "other"


def hybrid_to_uci(token: str) -> str:
    m = HYBRID.match(token)
    return f"{m.group(1)}{m.group(2)}{m.group(3)}"


# --- classification against the board ------------------------------------------------

def classify(fen: str, reply: str, cot: bool, harness_class: str | None = None) -> str:
    """Fine class for one reply. Replies the harness already read as UCI keep its verdict."""
    if harness_class == "legal":
        return "uci_legal"
    if harness_class == "readable_illegal":
        return "uci_illegal"
    import chess

    board = chess.Board(fen)
    token = candidate_token(reply, cot)
    kind = shape(token)
    if kind == "none":
        return "no_move"
    legal = {m.uci() for m in board.legal_moves}
    if kind == "uci":
        return "uci_legal" if token.lower() in legal else "uci_illegal"
    if kind == "hybrid":
        return "hybrid_legal" if hybrid_to_uci(token) in legal else "hybrid_illegal"
    try:
        board.parse_san(token)
        return "san_legal"
    except chess.IllegalMoveError:
        return "san_illegal"
    except chess.AmbiguousMoveError:
        return "san_illegal"  # a real move shape, but not one legal move: count as illegal
    except chess.InvalidMoveError:
        return "no_move"


# --- per-run summary -------------------------------------------------------------------

def _pct(n: int, d: int):
    return round(100.0 * n / d, 2) if d else None


def analyse_run(run_dir: Path) -> dict:
    manifest = json.loads((run_dir / "manifest.json").read_text(encoding="utf-8"))
    cond = manifest["condition"]
    cot = bool(cond["cot"])
    events = [json.loads(l) for l in (run_dir / "events.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
    done = {e["game"] for e in events if e["type"] == "game"}
    attempts = [e for e in events if e["type"] == "attempt" and e["game"] in done and e["class"] != "error"]

    first = [a for a in attempts if a["attempt"] == 1]
    fine = Counter(classify(a["fen"], a["reply"], cot, a["class"]) for a in first)
    n = len(first)
    any_format = fine["uci_legal"] + fine["san_legal"] + fine["hybrid_legal"]

    row = {
        "run_id": manifest["run_id"],
        "condition": cond["id"],
        "model": manifest["llm"].get("model"),
        "first_attempts": n,
        **{f"{c}_pct": _pct(fine[c], n) for c in FINE_CLASSES},
        "harness_legal_pct": _pct(fine["uci_legal"], n),
        "legal_any_format_pct": _pct(any_format, n),
        "wrong_format_but_legal_pct": _pct(fine["san_legal"] + fine["hybrid_legal"], n),
    }

    retries = [a for a in attempts if a["attempt"] == 2]
    if retries:
        firsts = {(a["game"], a["ply"]): a for a in first}
        by_reason = Counter()
        rescued = Counter()
        for r in retries:
            f = firsts.get((r["game"], r["ply"]))
            kind = "format" if f and f["class"] == "unreadable" else "illegal"
            by_reason[kind] += 1
            rescued[kind] += r["class"] == "legal"
        row.update(
            {
                "retries_after_format_feedback": by_reason["format"],
                "rescued_after_format_feedback_pct": _pct(rescued["format"], by_reason["format"]),
                "retries_after_illegal_feedback": by_reason["illegal"],
                "rescued_after_illegal_feedback_pct": _pct(rescued["illegal"], by_reason["illegal"]),
            }
        )
    return row


RETRY_FIELDS = [
    "retries_after_format_feedback",
    "rescued_after_format_feedback_pct",
    "retries_after_illegal_feedback",
    "rescued_after_illegal_feedback_pct",
]


def main(argv: list[str] | None = None) -> None:
    argv = argv if argv is not None else sys.argv[1:]
    runs = Path(argv[0]) if argv else ROOT / "runs"
    out = ROOT / "results" / "format_vs_legality.csv"
    dirs = [
        d for d in sorted(runs.iterdir())
        if d.is_dir() and not d.name.startswith("pilot_") and (d / "manifest.json").exists()
    ]
    rows = [analyse_run(d) for d in dirs]
    base = ["run_id", "condition", "model", "first_attempts", "harness_legal_pct", "legal_any_format_pct",
            "wrong_format_but_legal_pct"] + [f"{c}_pct" for c in FINE_CLASSES]
    fields = base + RETRY_FIELDS
    out.parent.mkdir(parents=True, exist_ok=True)
    with out.open("w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=fields)
        w.writeheader()
        w.writerows(rows)

    print("| Run | Legal (harness, UCI only) | Legal in any format | Wrong format but legal | No move at all |")
    print("|---|---|---|---|---|")
    for r in rows:
        print(f"| {r['run_id']} | {r['harness_legal_pct']}% | {r['legal_any_format_pct']}% | "
              f"{r['wrong_format_but_legal_pct']}% | {r['no_move_pct']}% |")
    for r in rows:
        if r.get("retries_after_format_feedback") is not None:
            print(f"\n{r['run_id']} retries: after format feedback {r['rescued_after_format_feedback_pct']}% legal "
                  f"(n={r['retries_after_format_feedback']}); after illegal-move feedback "
                  f"{r['rescued_after_illegal_feedback_pct']}% legal (n={r['retries_after_illegal_feedback']})")
    print(f"\nWrote {out.relative_to(ROOT)}")


if __name__ == "__main__":
    main()

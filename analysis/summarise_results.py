"""Summarise the tidy results table per block and reconcile it with thesis Figure 10.

Two views are produced for every block:
  * strict:  draws = only games drawn by the rules (1/2-1/2); unfinished games (*) kept apart
  * thesis:  the convention the thesis appears to use, where unfinished games count as draws

Usage:
    python analysis/summarise_results.py [data/original_results_tidy.csv] [results/]
"""

from __future__ import annotations

import csv
import sys
from collections import defaultdict
from pathlib import Path

# Thesis Figure 10 (values read from the figure). Colour mapping inferred from the
# log: "WIN" = Black won, "LOSS" = White won (see docs/RECONSTRUCTION_DOSSIER.md, D-07).
FIGURE_10 = {
    ("llama3.2", 0.2): {"win": 13.3, "loss": 6.7, "draw": 80.0},
    ("llama3.2", 0.8): {"win": 10.0, "loss": 6.7, "draw": 83.0},
    ("deepseek-r1", 0.2): {"win": 10.0, "loss": 5.0, "draw": 85.0},
    ("deepseek-r1", 0.8): {"win": 5.0, "loss": 0.0, "draw": 95.0},
    ("mistral:7b", 0.2): {"win": 15.0, "loss": 5.0, "draw": 80.0},
    ("mistral:7b", 0.8): {"win": 5.0, "loss": 10.0, "draw": 85.0},
    ("qwen2.5", 0.2): {"win": 0.0, "loss": 0.0, "draw": 100.0},
    ("qwen2.5", 0.8): {"win": 0.0, "loss": 0.0, "draw": 100.0},
}


def pct(k: int, n: int) -> float:
    return round(100 * k / n, 1) if n else 0.0


def main() -> None:
    src = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("data/original_results_tidy.csv")
    out_dir = Path(sys.argv[2]) if len(sys.argv) > 2 else Path("results")
    out_dir.mkdir(parents=True, exist_ok=True)

    blocks: dict[int, dict] = {}
    counts: dict[int, dict[str, int]] = defaultdict(lambda: defaultdict(int))
    with src.open(encoding="utf-8") as f:
        for row in csv.DictReader(f):
            b = int(row["block"])
            blocks.setdefault(b, row)
            counts[b][row["outcome"]] += 1

    rows = []
    for b, meta in sorted(blocks.items()):
        c = counts[b]
        n = sum(c.values())
        decisive = c["white_win"] + c["black_win"]
        rows.append(
            {
                "block": b,
                "model": meta["model"],
                "temperature": meta["temperature"],
                "date": meta["date"],
                "time": meta["time"],
                "rerun": meta["rerun"],
                "declared_runs": meta["declared_runs"],
                "games_logged": n,
                "white_win": c["white_win"],
                "black_win": c["black_win"],
                "draw_by_rules": c["draw"],
                "unfinished": c["unfinished"],
                "decisive_pct": pct(decisive, n),
                "draw_by_rules_pct": pct(c["draw"], n),
                "unfinished_pct": pct(c["unfinished"], n),
                "thesis_style_draw_pct": pct(c["draw"] + c["unfinished"], n),
                "black_win_pct": pct(c["black_win"], n),
                "white_win_pct": pct(c["white_win"], n),
            }
        )

    with (out_dir / "summary_by_block.csv").open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)

    # Reconciliation: which logged block(s) reproduce each Figure 10 bar?
    recon = []
    for (model, temp), fig in FIGURE_10.items():
        matches = [
            r for r in rows
            if r["model"] == model
            and abs(r["black_win_pct"] - fig["win"]) <= 0.5
            and abs(r["white_win_pct"] - fig["loss"]) <= 0.5
            and abs(r["thesis_style_draw_pct"] - fig["draw"]) <= 0.5
        ]
        recon.append(
            {
                "figure_10_bar": f"{model} @ {temp}",
                "figure_win_loss_draw": f"{fig['win']}/{fig['loss']}/{fig['draw']}",
                "matching_blocks": "; ".join(
                    f"block {r['block']} (TEMP {r['temperature']}, n={r['games_logged']}{', rerun' if r['rerun'] == 'True' else ''})"
                    for r in matches
                ) or "none",
                "label_agrees": any(float(r["temperature"]) == temp for r in matches),
            }
        )
    with (out_dir / "figure10_reconciliation.csv").open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(recon[0].keys()))
        writer.writeheader()
        writer.writerows(recon)

    for r in rows:
        print(
            f"block {r['block']:>2} {r['model']:<12} T={r['temperature']:<4} n={r['games_logged']:<3}"
            f" W(white)={r['white_win']:<2} B(black)={r['black_win']:<2} draw={r['draw_by_rules']:<2}"
            f" unfinished={r['unfinished']:<2} decisive={r['decisive_pct']:>5}%"
            f" thesis-style draw={r['thesis_style_draw_pct']:>5}%"
        )
    print()
    for r in recon:
        print(r)


if __name__ == "__main__":
    main()

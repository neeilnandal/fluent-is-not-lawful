"""Parse the recovered thesis results log (recovered/CHESS_MOVES.txt) into a tidy table.

The log is a hand-assembled text file: each block starts with a free-text header
(model, temperature, number of runs, date, time) followed by a pandas-style
"index,Game,Result" table. Results use PGN notation:
    1-0      White won
    0-1      Black won
    1/2-1/2  draw (by the rules of chess)
    *        game not finished (python-chess returns "*" when the game was stopped
             before the rules ended it, e.g. at a move cap)

Usage:
    python analysis/parse_results.py [path/to/CHESS_MOVES.txt] [path/to/output.csv]
"""

from __future__ import annotations

import csv
import re
import sys
from dataclasses import dataclass, asdict
from pathlib import Path

OUTCOMES = {
    "1-0": "white_win",
    "0-1": "black_win",
    "1/2-1/2": "draw",
    "*": "unfinished",
}

MODEL_PATTERNS = [
    (re.compile(r"GPT-?4O?-?MINI", re.I), "gpt-4o-mini"),
    (re.compile(r"DEEPSEEK", re.I), "deepseek-r1"),
    (re.compile(r"QWEN", re.I), "qwen2.5"),
    (re.compile(r"MISTRAL", re.I), "mistral:7b"),
    (re.compile(r"L+[MA]*AMA|LAMA", re.I), "llama3.2"),
]

ROW = re.compile(r"^\s*(\d+)\s*,\s*(\d+)\s*,\s*(1-0|0-1|1/2-1/2|\*)\s*$")
HEADER_TABLE = re.compile(r"^\s*index\s*,\s*Game\s*,\s*Result\s*$", re.I)
TEMP = re.compile(r"TEMP\s*[:;]\s*([0-9.]+)", re.I)
RUNS = re.compile(r"(\d+)\s*RUNS", re.I)
DATE = re.compile(r"(\d{1,2})-(\d{2})-(\d{2,4})")
CLOCK = re.compile(r"\b(\d{1,2})[:;](\d{2})\b")


@dataclass
class Game:
    block: int
    header: str
    model: str
    temperature: float | None
    declared_runs: int | None
    date: str | None
    time: str | None
    rerun: bool
    index: int
    game: int
    result: str
    outcome: str


def _model(header: str) -> str:
    for pattern, name in MODEL_PATTERNS:
        if pattern.search(header):
            return name
    return "unknown"


def _date(header: str) -> str | None:
    m = DATE.search(header)
    if not m:
        return None
    day, month, year = m.groups()
    year = year if len(year) == 4 else "20" + year
    return f"{year}-{month}-{int(day):02d}"


def _time(header: str) -> str | None:
    # Remove the TEMP value first so "TEMP:0.8" is not read as a clock time.
    cleaned = TEMP.sub("", header)
    m = CLOCK.search(cleaned)
    return f"{int(m.group(1)):02d}:{m.group(2)}" if m else None


def parse(text: str) -> list[Game]:
    games: list[Game] = []
    header_lines: list[str] = []
    block = 0
    in_table = False
    current = None
    for raw in text.splitlines():
        line = raw.strip()
        if not line:
            continue
        if HEADER_TABLE.match(line):
            header = " ".join(header_lines)
            block += 1
            current = dict(
                block=block,
                header=header,
                model=_model(header),
                temperature=float(TEMP.search(header).group(1)) if TEMP.search(header) else None,
                declared_runs=int(RUNS.search(header).group(1)) if RUNS.search(header) else None,
                date=_date(header),
                time=_time(header),
                rerun="RERUN" in header.upper(),
            )
            header_lines = []
            in_table = True
            continue
        m = ROW.match(line)
        if m and in_table and current is not None:
            idx, game, result = m.groups()
            games.append(Game(**current, index=int(idx), game=int(game), result=result, outcome=OUTCOMES[result]))
            continue
        # Any other non-empty line starts (or continues) the next block's header.
        in_table = False
        header_lines.append(line)
    return games


def main() -> None:
    src = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("recovered/CHESS_MOVES.txt")
    out = Path(sys.argv[2]) if len(sys.argv) > 2 else Path("data/original_results_tidy.csv")
    games = parse(src.read_text(encoding="utf-8"))
    out.parent.mkdir(parents=True, exist_ok=True)
    with out.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(asdict(games[0]).keys()))
        writer.writeheader()
        for g in games:
            writer.writerow(asdict(g))
    print(f"Parsed {len(games)} games in {games[-1].block} blocks -> {out}")


if __name__ == "__main__":
    main()

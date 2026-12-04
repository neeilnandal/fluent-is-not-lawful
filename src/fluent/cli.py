"""Command line: check the set-up, pilot, run, summarise.

    python -m fluent check  --model llama3.2:3b --stockfish /path/to/stockfish
    python -m fluent pilot  --condition A3 --games 1 --model llama3.2:3b --stockfish ...
    python -m fluent run    --condition H0 --games 30 --model llama3.2:3b --stockfish ...
    python -m fluent summarise

(Run from the repository root with ``PYTHONPATH=src``, or after ``pip install -e .``.)
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import platform
import re
import subprocess
import sys
import time
from pathlib import Path

from . import __version__, conditions, prompts, summary
from .runner import EventLog, GameRunner, completed_games

DEFAULT_RUNS = Path("runs")


def _now() -> str:
    return dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")


def _git_commit() -> str | None:
    try:
        out = subprocess.run(["git", "rev-parse", "HEAD"], capture_output=True, text=True, check=True)
        dirty = subprocess.run(["git", "status", "--porcelain"], capture_output=True, text=True).stdout.strip()
        return out.stdout.strip() + ("+dirty" if dirty else "")
    except Exception:  # noqa: BLE001
        return None


def _slug(text: str) -> str:
    return re.sub(r"[^A-Za-z0-9.-]+", "-", text).strip("-")


def _make_players(args, condition):
    from .players import OllamaLLM, StockfishOpponent

    llm = OllamaLLM(args.model, host=args.host, timeout=args.timeout)
    opponent = None
    if condition.opponent == "stockfish":
        if not args.stockfish:
            sys.exit("This condition plays Stockfish: pass --stockfish /path/to/stockfish")
        opponent = StockfishOpponent(args.stockfish, skill_level=args.skill, movetime=args.movetime)
    return llm, opponent


def _manifest(args, condition, llm, opponent, run_id: str) -> dict:
    import chess

    return {
        "run_id": run_id,
        "harness_version": __version__,
        "git_commit": _git_commit(),
        "started_at": _now(),
        "condition": condition.to_dict(),
        "prompts": prompts.templates_snapshot(),
        "llm": llm.describe(),
        "opponent": opponent.describe() if opponent else {"engine": "self-play"},
        "seed": args.seed,
        "games_requested": args.games,
        "python": platform.python_version(),
        "python_chess": chess.__version__,
        "platform": platform.platform(),
    }


def _start(args, prefix: str = ""):
    from .referee import ChessReferee

    condition = conditions.get(args.condition)
    llm, opponent = _make_players(args, condition)
    run_id = f"{prefix}{condition.id}_{_slug(args.model)}_seed{args.seed}"
    run_dir = Path(args.runs) / run_id
    run_dir.mkdir(parents=True, exist_ok=True)
    events_path = run_dir / "events.jsonl"
    manifest_path = run_dir / "manifest.json"

    manifest = _manifest(args, condition, llm, opponent, run_id)
    if not manifest.get("llm", {}).get("digest"):
        print(f"WARNING: no model digest recorded ({manifest['llm'].get('digest_error')})", file=sys.stderr)
    if manifest_path.exists():
        old = json.loads(manifest_path.read_text(encoding="utf-8"))
        if old["condition"] != manifest["condition"] or old["llm"].get("digest") != manifest["llm"].get("digest"):
            sys.exit(f"{run_dir} holds a different condition or model digest; use a new --seed or --runs folder")
        dropped = summary.drop_incomplete_games(events_path)
        old.setdefault("resumed_at", []).append(_now())
        old["games_requested"] = max(old.get("games_requested", 0), args.games)
        manifest = old
        print(f"Resuming {run_id}: dropped {dropped} events from an unfinished game")
    manifest_path.write_text(json.dumps(manifest, indent=2), encoding="utf-8")

    log = EventLog(events_path)
    runner = GameRunner(condition, llm, opponent, ChessReferee, log, seed=args.seed, on_progress=print)
    return runner, log, opponent, events_path, run_dir


def cmd_run(args, prefix: str = "") -> Path:
    runner, log, opponent, events_path, run_dir = _start(args, prefix)
    skip = completed_games(events_path)
    try:
        runner.run(args.games, skip=skip)
    finally:
        log.close()
        if opponent:
            opponent.close()
    row = summary.summarise_run(run_dir)
    print(json.dumps(row, indent=2))
    return run_dir


def cmd_pilot(args) -> None:
    start = time.perf_counter()
    run_dir = cmd_run(args, prefix="pilot_")
    elapsed = time.perf_counter() - start
    row = summary.summarise_run(run_dir)
    games = max(row["games"], 1)
    per_game = elapsed / games
    print(f"\nPilot: {games} game(s) in {elapsed / 60:.1f} min, {per_game / 60:.1f} min per game")
    for n in (10, 20, 30, 50):
        print(f"  {n:>3} games of {args.condition}: about {n * per_game / 3600:.1f} h")


def cmd_check(args) -> None:
    ok = True
    try:
        import chess

        print(f"python-chess {chess.__version__}: ok")
    except ImportError:
        print("python-chess: MISSING (pip install -r requirements.txt)")
        ok = False
    from .players import OllamaLLM

    info = OllamaLLM(args.model, host=args.host).describe()
    print(f"Ollama {info.get('ollama_version', info.get('ollama_version_error'))}")
    print(f"Model {args.model}: digest {info.get('digest') or info.get('digest_error')}")
    ok &= bool(info.get("digest"))
    if args.stockfish:
        try:
            from .players import StockfishOpponent

            sf = StockfishOpponent(args.stockfish, skill_level=args.skill, movetime=args.movetime)
            print(f"Stockfish: {sf.describe()}")
            sf.close()
        except Exception as exc:  # noqa: BLE001
            print(f"Stockfish: FAILED ({exc})")
            ok = False
    else:
        print("Stockfish: not checked (no --stockfish given)")
    sys.exit(0 if ok else 1)


def cmd_summarise(args) -> None:
    out = Path(args.out)
    rows = summary.summarise_all(Path(args.runs), out)
    for r in rows:
        print(
            f"{r['run_id']:<40} games {r['games']:>3}  W/D/L/unf {r['win']}/{r['draw']}/{r['loss']}/{r['unfinished']}"
            f"  legal {r['first_legal_pct']}%  illegal {r['first_readable_illegal_pct']}%"
            f"  unreadable {r['first_unreadable_pct']}%"
        )
    print(f"Wrote {out}")


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="fluent", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)

    def add_common(sp, games_default: int):
        sp.add_argument("--condition", choices=list(conditions.CONDITIONS), required=True)
        sp.add_argument("--games", type=int, default=games_default)
        add_setup(sp)
        sp.add_argument("--seed", type=int, default=2026)
        sp.add_argument("--runs", default=str(DEFAULT_RUNS))
        sp.add_argument("--timeout", type=float, default=300.0, help="seconds per model call")

    def add_setup(sp):
        sp.add_argument("--model", default="llama3.2:3b")
        sp.add_argument("--host", default="http://localhost:11434")
        sp.add_argument("--stockfish", help="path to the Stockfish binary")
        sp.add_argument("--skill", type=int, default=0, help="Stockfish Skill Level (0-20); low = 0")
        sp.add_argument("--movetime", type=float, default=0.05, help="Stockfish seconds per move")

    add_common(sub.add_parser("run", help="play games under one condition"), 30)
    add_common(sub.add_parser("pilot", help="time a few games and project run lengths"), 1)
    add_setup(sub.add_parser("check", help="check python-chess, Ollama, model digest and Stockfish"))
    s = sub.add_parser("summarise", help="one row per run -> CSV")
    s.add_argument("--runs", default=str(DEFAULT_RUNS))
    s.add_argument("--out", default="results/new_runs_summary.csv")
    return p


def main(argv: list[str] | None = None) -> None:
    args = build_parser().parse_args(argv)
    {"run": cmd_run, "pilot": cmd_pilot, "check": cmd_check, "summarise": cmd_summarise}[args.cmd](args)


if __name__ == "__main__":
    main()

"""Plays games under one condition and logs every step.

What happens on each of the model's turns:

1. Build the prompt for the condition and ask the model.
2. Read a move from the reply and class it (unreadable / readable but
   illegal / legal).
3. Legal: play it. Not legal: under A4, send the referee's reason back for
   one retry; otherwise (or if the retry also fails) play a random legal move,
   as the thesis harness did. The log records which source each move came from.

Games end by the rules of chess or at the half-move cap. Capped games are
recorded as unfinished (``*``), never as draws (dossier D-05).

The log is JSON Lines, one event per line, written as it happens, so a run
that dies overnight loses at most the game in progress and can be resumed.
"""

from __future__ import annotations

import json
import random
from dataclasses import dataclass
from pathlib import Path
from typing import Callable, Protocol

from . import parsing, prompts
from .conditions import RETRY_THEN_SWAP, Condition

MAX_CONSECUTIVE_ERRORS = 3


class LLM(Protocol):
    def generate(self, system: str, prompt: str, options: dict, seed: int): ...


class Opponent(Protocol):
    def choose_move(self, referee) -> str: ...


class RunAborted(RuntimeError):
    """Raised when the model server keeps failing, so a run never fills up with random moves silently."""


@dataclass
class GameSummary:
    game: int
    llm_colour: str
    result: str
    termination: str | None
    plies: int
    llm_outcome: str


def llm_outcome(result: str, llm_colour: str) -> str:
    """Outcome from the model's side: win / loss / draw / unfinished (self-play: decisive / draw / unfinished)."""
    if result == "*":
        return "unfinished"
    if result == "1/2-1/2":
        return "draw"
    if llm_colour == "both":
        return "decisive"
    white_won = result == "1-0"
    return "win" if white_won == (llm_colour == "White") else "loss"


class EventLog:
    def __init__(self, path: Path):
        self.path = path
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._fh = self.path.open("a", encoding="utf-8")

    def write(self, event: dict) -> None:
        self._fh.write(json.dumps(event, ensure_ascii=False) + "\n")
        self._fh.flush()

    def close(self) -> None:
        self._fh.close()


def completed_games(path: Path) -> set[int]:
    """Games already finished in an existing log (for resuming a run)."""
    done: set[int] = set()
    if not path.exists():
        return done
    with path.open(encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if not line:
                continue
            ev = json.loads(line)
            if ev.get("type") == "game":
                done.add(ev["game"])
    return done


def game_rng(seed: int, condition_id: str, game: int) -> random.Random:
    return random.Random(f"{seed}|{condition_id}|{game}")


class GameRunner:
    def __init__(
        self,
        condition: Condition,
        llm: LLM,
        opponent: Opponent | None,
        referee_factory: Callable[[], object],
        log: EventLog,
        seed: int = 2026,
        on_progress: Callable[[str], None] | None = None,
    ):
        if condition.opponent == "stockfish" and opponent is None:
            raise ValueError(f"Condition {condition.id} needs a Stockfish opponent")
        self.c = condition
        self.llm = llm
        self.opponent = opponent
        self.referee_factory = referee_factory
        self.log = log
        self.seed = seed
        self.on_progress = on_progress or (lambda _msg: None)
        self._consecutive_errors = 0

    # ------------------------------------------------------------------------------
    def llm_colour_for(self, game: int) -> str:
        if self.c.opponent == "self":
            return "both"
        return "White" if game % 2 == 0 else "Black"

    def play_game(self, game: int) -> GameSummary:
        ref = self.referee_factory()
        rng = game_rng(self.seed, self.c.id, game)
        llm_colour = self.llm_colour_for(game)

        while not ref.is_over() and ref.ply < self.c.max_plies:
            colour = ref.colour_to_move
            if llm_colour in ("both", colour):
                uci, source = self._llm_turn(ref, game, colour, rng)
                by = "llm"
            else:
                uci, source, by = self.opponent.choose_move(ref), "engine", "opponent"
            ply = ref.ply
            ref.push(uci)
            self.log.write({"type": "move", "game": game, "ply": ply, "colour": colour, "by": by, "uci": uci, "source": source})

        result = ref.result()
        summary = GameSummary(
            game=game,
            llm_colour=llm_colour,
            result=result,
            termination=ref.termination() if result != "*" else "half_move_cap",
            plies=ref.ply,
            llm_outcome=llm_outcome(result, llm_colour),
        )
        self.log.write({"type": "game", **summary.__dict__})
        self.on_progress(
            f"game {game}: {summary.result} ({summary.termination}, {summary.plies} plies, model {summary.llm_outcome})"
        )
        return summary

    # ------------------------------------------------------------------------------
    def _ask(self, ref, game: int, colour: str, attempt: int, system: str, prompt: str, rng: random.Random):
        legal = ref.legal_uci()
        reply = self.llm.generate(system, prompt, dict(self.c.options), seed=rng.randrange(2**31))
        if reply.error:
            self._consecutive_errors += 1
            if self._consecutive_errors >= MAX_CONSECUTIVE_ERRORS:
                raise RunAborted(f"{MAX_CONSECUTIVE_ERRORS} model errors in a row; last: {reply.error}")
            cls, parsed = "error", parsing.Parsed(None, None)
        else:
            self._consecutive_errors = 0
            parsed = parsing.parse_reply(reply.text, cot=self.c.cot)
            cls = parsing.classify(parsed.lenient, set(legal))
        reason = ref.explain(parsed.lenient) if cls in (parsing.UNREADABLE, parsing.READABLE_ILLEGAL) else None
        self.log.write(
            {
                "type": "attempt",
                "game": game,
                "ply": ref.ply,
                "colour": colour,
                "attempt": attempt,
                "fen": ref.fen,
                "n_legal": len(legal),
                "system": system,
                "prompt": prompt,
                "reply": reply.text,
                "strict_move": parsed.strict,
                "strict_class": parsing.classify(parsed.strict, set(legal)) if not reply.error else "error",
                "move": parsed.lenient,
                "class": cls,
                "reason": reason,
                "seconds": round(reply.seconds, 3),
                "eval_count": reply.eval_count,
                "error": reply.error,
            }
        )
        return parsed, cls, reason

    def _llm_turn(self, ref, game: int, colour: str, rng: random.Random) -> tuple[str, str]:
        system, prompt = prompts.build_prompt(
            self.c,
            colour=colour,
            fen=ref.fen,
            legal_uci=ref.legal_uci(),
            history_uci=ref.history_uci(),
        )
        parsed, cls, reason = self._ask(ref, game, colour, 1, system, prompt, rng)
        if cls == parsing.LEGAL:
            return parsed.lenient, "model"

        if self.c.on_illegal == RETRY_THEN_SWAP and cls != "error":
            retry = prompts.build_retry_prompt(prompt, parsed.lenient, reason, cot=self.c.cot)
            parsed, cls, _ = self._ask(ref, game, colour, 2, system, retry, rng)
            if cls == parsing.LEGAL:
                return parsed.lenient, "model_retry"

        return rng.choice(ref.legal_uci()), "random_swap"

    # ------------------------------------------------------------------------------
    def run(self, games: int, skip: set[int] | None = None) -> list[GameSummary]:
        skip = skip or set()
        out = []
        for g in range(games):
            if g in skip:
                continue
            out.append(self.play_game(g))
        return out

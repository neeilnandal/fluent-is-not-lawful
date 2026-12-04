"""Stand-ins for the referee and players, so the harness logic is tested without
python-chess, Ollama or Stockfish. The real referee has its own tests in
test_referee.py, which run wherever python-chess is installed."""

from __future__ import annotations

from dataclasses import dataclass


class FakeReferee:
    """A toy game: the same small set of legal moves every ply; ends after ``end_after`` plies."""

    LEGAL = ["a2a3", "b2b3", "c2c3"]

    def __init__(self, end_after: int | None = None, result: str = "1-0"):
        self.moves: list[str] = []
        self.end_after = end_after
        self._result = result

    @property
    def fen(self) -> str:
        return f"fake-fen-{len(self.moves)}"

    @property
    def colour_to_move(self) -> str:
        return "White" if len(self.moves) % 2 == 0 else "Black"

    @property
    def ply(self) -> int:
        return len(self.moves)

    def legal_uci(self) -> list[str]:
        return list(self.LEGAL)

    def history_uci(self) -> list[str]:
        return list(self.moves)

    def push(self, uci: str) -> None:
        if uci not in self.LEGAL:
            raise ValueError(uci)
        self.moves.append(uci)

    def is_over(self) -> bool:
        return self.end_after is not None and len(self.moves) >= self.end_after

    def result(self) -> str:
        return self._result if self.is_over() else "*"

    def termination(self):
        return "checkmate" if self.is_over() else None

    def explain(self, uci):
        return "no move found." if uci is None else f"{uci} is not legal here."


@dataclass
class FakeReply:
    text: str
    seconds: float = 0.01
    eval_count: int | None = 3
    error: str | None = None


class ScriptedLLM:
    """Returns the scripted replies in order, then repeats the last one."""

    def __init__(self, replies):
        self.replies = list(replies)
        self.calls: list[dict] = []

    def generate(self, system, prompt, options, seed):
        self.calls.append({"system": system, "prompt": prompt, "options": options, "seed": seed})
        item = self.replies[min(len(self.calls) - 1, len(self.replies) - 1)]
        return item if isinstance(item, FakeReply) else FakeReply(item)


class FirstLegalOpponent:
    def choose_move(self, referee) -> str:
        return referee.legal_uci()[0]

"""Prompt builders.

Design rules (dossier D-14 and section 9):

* Prompts tell the model the harness's *real* rules. The recovered thesis
  prompt said an illegal move would end the game; in fact a random legal move
  was played. Here the stated consequence matches what the code does.
* Conditions differ only in the parts listed in ``conditions.py``. The shared
  wording (role, colour, answer format) is identical across conditions.
* ``PROMPT_VERSION`` is written into every run manifest; change it whenever
  any template text changes.
"""

from __future__ import annotations

from .conditions import RETRY_THEN_SWAP, Condition

PROMPT_VERSION = "2026-12-04.1"

SYSTEM_SHORT = (
    "You are playing a game of chess. "
    "Reply with exactly one move in UCI format (for example e2e4, or e7e8q for a promotion). "
    "Do not write anything else."
)

SYSTEM_COT = (
    "You are playing a game of chess. "
    "Think step by step about the position, then finish with one final line of the form "
    "MOVE: <move in UCI format> (for example MOVE: e2e4, or MOVE: e7e8q for a promotion)."
)


def _consequence(condition: Condition) -> str:
    if condition.on_illegal == RETRY_THEN_SWAP:
        return (
            "If your move is not legal, the referee will tell you why and you get one more try. "
            "If that move is not legal either, a random legal move is played for you."
        )
    return "If your move is not legal, a random legal move is played for you."


def format_history(history_uci: list[str]) -> str:
    """Moves so far as numbered UCI pairs: '1. e2e4 e7e5 2. g1f3'."""
    if not history_uci:
        return "(no moves yet: this is the starting position)"
    parts = []
    for i, mv in enumerate(history_uci):
        if i % 2 == 0:
            parts.append(f"{i // 2 + 1}. {mv}")
        else:
            parts.append(mv)
    return " ".join(parts)


def build_prompt(
    condition: Condition,
    *,
    colour: str,
    fen: str,
    legal_uci: list[str],
    history_uci: list[str],
) -> tuple[str, str]:
    """Return (system, prompt) for the first attempt at a move."""
    lines = [f"You are playing {colour}. It is your move."]
    if condition.show_fen:
        lines.append(f"Current position (FEN): {fen}")
    if condition.show_history:
        lines.append("The game started from the standard starting position.")
        lines.append(f"Moves so far (UCI): {format_history(history_uci)}")
    if condition.show_legal_moves:
        lines.append(f"Legal moves (UCI): {', '.join(legal_uci)}")
        lines.append("Choose exactly one move from the legal moves list.")
    lines.append(_consequence(condition))
    if condition.cot:
        lines.append("Think step by step, then end with the line MOVE: <your move in UCI format>.")
    else:
        lines.append("Respond with ONLY the move in UCI format. No explanation.")
    system = SYSTEM_COT if condition.cot else SYSTEM_SHORT
    return system, "\n".join(lines)


def build_retry_prompt(first_prompt: str, rejected_reply_move: str | None, reason: str, cot: bool) -> str:
    """Second attempt (A4): the original prompt plus the referee's reason."""
    shown = rejected_reply_move if rejected_reply_move else "your reply"
    tail = (
        "Think step by step, then end with the line MOVE: <your move in UCI format>."
        if cot
        else "Respond with ONLY the move in UCI format."
    )
    return (
        f"{first_prompt}\n\n"
        f"The referee rejected {shown}: {reason}\n"
        f"This is your last try. {tail}"
    )


def templates_snapshot() -> dict:
    """Template text written into the run manifest, so prompts can be audited later."""
    return {
        "version": PROMPT_VERSION,
        "system_short": SYSTEM_SHORT,
        "system_cot": SYSTEM_COT,
    }

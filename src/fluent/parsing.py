"""Reading a move out of a model reply, and classing the reply.

Every reply is put in exactly one class (dossier D-03):

* ``unreadable``          no UCI-shaped move can be found in the reply
* ``readable_illegal``    a UCI-shaped move was found, but it is not legal here
* ``legal``               a UCI-shaped move was found and it is legal

Two readings are recorded for every reply:

* ``strict``  the whole reply, stripped, is exactly one UCI move. This is the
  rule the recovered thesis harness applied (``re.fullmatch``).
* ``lenient`` the move a reasonable referee would take: for short-answer
  conditions the first UCI-shaped token; for chain-of-thought the move on the
  last ``MOVE:`` line (falling back to the last UCI-shaped token).

The harness acts on the lenient reading. Both are logged, so the thesis-style
strict count can be recomputed from the same data.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

UCI_TOKEN = re.compile(r"(?<![a-z0-9])([a-h][1-8][a-h][1-8][qrbn]?)(?![a-z0-9])")
UCI_FULL = re.compile(r"[a-h][1-8][a-h][1-8][qrbn]?")
MOVE_LINE = re.compile(r"MOVE\s*:\s*\**\s*([a-h][1-8][a-h][1-8][qrbn]?)", re.IGNORECASE)

UNREADABLE = "unreadable"
READABLE_ILLEGAL = "readable_illegal"
LEGAL = "legal"
CLASSES = (UNREADABLE, READABLE_ILLEGAL, LEGAL)


@dataclass(frozen=True)
class Parsed:
    strict: str | None
    lenient: str | None


def parse_reply(reply: str, cot: bool) -> Parsed:
    text = (reply or "").strip()
    strict = text if UCI_FULL.fullmatch(text) else None

    lowered = text.lower()
    lenient: str | None = None
    if cot:
        lines = MOVE_LINE.findall(text)
        if lines:
            lenient = lines[-1].lower()
        else:
            tokens = UCI_TOKEN.findall(lowered)
            lenient = tokens[-1] if tokens else None
    else:
        tokens = UCI_TOKEN.findall(lowered)
        lenient = tokens[0] if tokens else None
    return Parsed(strict=strict, lenient=lenient)


def classify(move: str | None, legal_uci: set[str] | frozenset[str]) -> str:
    if move is None:
        return UNREADABLE
    return LEGAL if move in legal_uci else READABLE_ILLEGAL

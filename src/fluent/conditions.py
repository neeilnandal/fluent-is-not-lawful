"""The experimental conditions (dossier section 9).

Each condition changes one thing against H0, the thesis-like set-up. Keeping
them as plain data means the full design is visible in one place and is
written into every run's manifest.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass, field

# The recovered harness used these sampling settings (recovered/ollama_chess.py).
THESIS_OPTIONS = {"temperature": 0.9, "top_p": 0.9, "num_predict": 10}

# Chain-of-thought needs room to think. The thesis-era budget of 10 tokens
# would cut any reasoning off before the answer line, so A3/A4 get 512.
COT_OPTIONS = {"temperature": 0.9, "top_p": 0.9, "num_predict": 512}

# WA-3: the automated thesis runs stopped games at 200 half-moves.
MAX_PLIES = 200

RANDOM_SWAP = "random_swap"
RETRY_THEN_SWAP = "retry_then_swap"


@dataclass(frozen=True)
class Condition:
    id: str
    label: str
    show_fen: bool
    show_legal_moves: bool
    show_history: bool
    cot: bool
    on_illegal: str
    opponent: str  # "stockfish" or "self"
    options: dict = field(default_factory=dict)
    max_plies: int = MAX_PLIES

    def to_dict(self) -> dict:
        return asdict(self)


CONDITIONS: dict[str, Condition] = {
    c.id: c
    for c in [
        Condition(
            id="H0",
            label="Thesis-like: board + legal-move list, short answer, random swap",
            show_fen=True,
            show_legal_moves=True,
            show_history=False,
            cot=False,
            on_illegal=RANDOM_SWAP,
            opponent="stockfish",
            options=THESIS_OPTIONS,
        ),
        Condition(
            id="H0-self",
            label="H0 in self-play with a 200 half-move cap (reconstruction check, WA-3)",
            show_fen=True,
            show_legal_moves=True,
            show_history=False,
            cot=False,
            on_illegal=RANDOM_SWAP,
            opponent="self",
            options=THESIS_OPTIONS,
        ),
        Condition(
            id="A1",
            label="No legal-move list: board only",
            show_fen=True,
            show_legal_moves=False,
            show_history=False,
            cot=False,
            on_illegal=RANDOM_SWAP,
            opponent="stockfish",
            options=THESIS_OPTIONS,
        ),
        Condition(
            id="A2",
            label="History only: no board, no list",
            show_fen=False,
            show_legal_moves=False,
            show_history=True,
            cot=False,
            on_illegal=RANDOM_SWAP,
            opponent="stockfish",
            options=THESIS_OPTIONS,
        ),
        Condition(
            id="A3",
            label="Chain-of-thought with an adequate output budget: board, no list",
            show_fen=True,
            show_legal_moves=False,
            show_history=False,
            cot=True,
            on_illegal=RANDOM_SWAP,
            opponent="stockfish",
            options=COT_OPTIONS,
        ),
        Condition(
            id="A4",
            label="Chain-of-thought + one retry carrying the referee's reason",
            show_fen=True,
            show_legal_moves=False,
            show_history=False,
            cot=True,
            on_illegal=RETRY_THEN_SWAP,
            opponent="stockfish",
            options=COT_OPTIONS,
        ),
    ]
}


def get(condition_id: str) -> Condition:
    try:
        return CONDITIONS[condition_id]
    except KeyError:
        known = ", ".join(CONDITIONS)
        raise ValueError(f"Unknown condition {condition_id!r}; known: {known}") from None

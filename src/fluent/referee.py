"""The referee: python-chess holds the true board and decides legality.

The referee is the only part of the harness that knows the rules. It also
writes the plain-English reason a move was rejected, which condition A4 hands
back to the model for its one retry.
"""

from __future__ import annotations

try:
    import chess
except ImportError as exc:  # pragma: no cover - exercised only without python-chess
    raise ImportError(
        "python-chess is required for real games: pip install -r requirements.txt"
    ) from exc

COLOUR_NAME = {chess.WHITE: "White", chess.BLACK: "Black"}


class ChessReferee:
    def __init__(self, fen: str | None = None):
        self.board = chess.Board(fen) if fen else chess.Board()
        self._start_fen = self.board.fen()

    # --- state the prompts need -------------------------------------------------
    @property
    def fen(self) -> str:
        return self.board.fen()

    @property
    def colour_to_move(self) -> str:
        return COLOUR_NAME[self.board.turn]

    @property
    def ply(self) -> int:
        return len(self.board.move_stack)

    def legal_uci(self) -> list[str]:
        return sorted(m.uci() for m in self.board.legal_moves)

    def history_uci(self) -> list[str]:
        return [m.uci() for m in self.board.move_stack]

    # --- moves and results ------------------------------------------------------
    def push(self, uci: str) -> None:
        move = chess.Move.from_uci(uci)
        if move not in self.board.legal_moves:
            raise ValueError(f"Referee refused illegal move {uci} in {self.fen}")
        self.board.push(move)

    def is_over(self) -> bool:
        return self.board.is_game_over()

    def result(self) -> str:
        """'1-0', '0-1', '1/2-1/2', or '*' if the game has not ended by the rules."""
        return self.board.result()

    def termination(self) -> str | None:
        outcome = self.board.outcome()
        return outcome.termination.name.lower() if outcome else None

    # --- explanations for A4 ------------------------------------------------------
    def explain(self, uci: str | None) -> str:
        """Why a reply is not a legal move here, in one plain sentence."""
        if uci is None:
            return "no move in UCI format (like e2e4) was found in your reply."
        try:
            move = chess.Move.from_uci(uci)
        except ValueError:
            return f"{uci} is not a valid UCI move."
        if move in self.board.legal_moves:
            return f"{uci} is legal."  # callers should not ask, but stay truthful

        board = self.board
        from_name = chess.square_name(move.from_square)
        to_name = chess.square_name(move.to_square)
        piece = board.piece_at(move.from_square)
        if piece is None:
            return f"there is no piece on {from_name}."
        if piece.color != board.turn:
            return f"the piece on {from_name} belongs to your opponent; you are playing {COLOUR_NAME[board.turn]}."

        piece_name = chess.piece_name(piece.piece_type)
        if move.promotion is None and piece.piece_type == chess.PAWN:
            promo = chess.Move(move.from_square, move.to_square, promotion=chess.QUEEN)
            if promo in board.legal_moves:
                return f"a pawn reaching the last rank must name its promotion piece, for example {promo.uci()}."
        if board.is_pseudo_legal(move):
            if board.is_check():
                return f"your king is in check, and moving the {piece_name} from {from_name} to {to_name} does not get it out of check."
            return f"moving the {piece_name} from {from_name} to {to_name} would leave your king in check."
        return f"the {piece_name} on {from_name} cannot move to {to_name}."

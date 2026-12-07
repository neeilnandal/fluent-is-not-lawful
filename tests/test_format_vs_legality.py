import importlib.util
import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "analysis"))

import format_vs_legality as fvl  # noqa: E402

HAS_CHESS = importlib.util.find_spec("chess") is not None
START = "rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1"


class TokenTest(unittest.TestCase):
    def test_short_answer_first_token(self):
        self.assertEqual(fvl.candidate_token(" e4.\n", cot=False), "e4")
        self.assertEqual(fvl.candidate_token("**Nf3** is best", cot=False), "Nf3")

    def test_cot_last_move_line(self):
        reply = "I like d4.\nMOVE: d4\nWait.\nMOVE: **Qf5** pressure"
        self.assertEqual(fvl.candidate_token(reply, cot=True), "Qf5")

    def test_cot_without_move_line(self):
        self.assertIsNone(fvl.candidate_token("I would push a pawn.", cot=True))

    def test_shapes(self):
        self.assertEqual(fvl.shape("e2e4"), "uci")
        self.assertEqual(fvl.shape("Nb3d5"), "hybrid")
        self.assertEqual(fvl.shape("Ng1-f3"), "hybrid")
        self.assertEqual(fvl.shape("Nf3"), "other")
        self.assertEqual(fvl.shape(None), "none")
        self.assertEqual(fvl.hybrid_to_uci("Ng1-f3"), "g1f3")


@unittest.skipUnless(HAS_CHESS, "python-chess not installed")
class ClassifyTest(unittest.TestCase):
    def test_harness_verdicts_kept(self):
        self.assertEqual(fvl.classify(START, "I play e2e4", False, "legal"), "uci_legal")
        self.assertEqual(fvl.classify(START, "e2e5", False, "readable_illegal"), "uci_illegal")

    def test_unreadable_replies_reread(self):
        self.assertEqual(fvl.classify(START, "e4", False, "unreadable"), "san_legal")
        self.assertEqual(fvl.classify(START, "e5", False, "unreadable"), "san_illegal")
        self.assertEqual(fvl.classify(START, "Nf3", False, "unreadable"), "san_legal")
        self.assertEqual(fvl.classify(START, "Qf5", False, "unreadable"), "san_illegal")
        self.assertEqual(fvl.classify(START, "MOVE: Ng1f3", True, "unreadable"), "hybrid_legal")
        self.assertEqual(fvl.classify(START, "MOVE: Nb3d5", True, "unreadable"), "hybrid_illegal")
        self.assertEqual(fvl.classify(START, "Knight to f3", False, "unreadable"), "no_move")
        self.assertEqual(fvl.classify(START, "I would push a pawn.", True, "unreadable"), "no_move")

    def test_run_summary_and_retry_split(self):
        with tempfile.TemporaryDirectory() as tmp:
            d = Path(tmp)
            (d / "manifest.json").write_text(json.dumps(
                {"run_id": "A4_t", "condition": {"id": "A4", "cot": True}, "llm": {"model": "fake"}}))
            ev = [
                # ply 0: format error, retry legal
                {"type": "attempt", "game": 0, "ply": 0, "attempt": 1, "fen": START, "reply": "MOVE: e4", "class": "unreadable"},
                {"type": "attempt", "game": 0, "ply": 0, "attempt": 2, "fen": START, "reply": "MOVE: e2e4", "class": "legal"},
                # ply 2: illegal move, retry still illegal
                {"type": "attempt", "game": 0, "ply": 2, "attempt": 1, "fen": START, "reply": "MOVE: e2e5", "class": "readable_illegal"},
                {"type": "attempt", "game": 0, "ply": 2, "attempt": 2, "fen": START, "reply": "MOVE: e2e5", "class": "readable_illegal"},
                {"type": "game", "game": 0},
                # unfinished game 1 is ignored
                {"type": "attempt", "game": 1, "ply": 0, "attempt": 1, "fen": START, "reply": "MOVE: e2e4", "class": "legal"},
            ]
            (d / "events.jsonl").write_text("\n".join(json.dumps(e) for e in ev))
            row = fvl.analyse_run(d)
            self.assertEqual(row["first_attempts"], 2)
            self.assertEqual(row["harness_legal_pct"], 0.0)
            self.assertEqual(row["legal_any_format_pct"], 50.0)
            self.assertEqual(row["wrong_format_but_legal_pct"], 50.0)
            self.assertEqual(row["rescued_after_format_feedback_pct"], 100.0)
            self.assertEqual(row["rescued_after_illegal_feedback_pct"], 0.0)


if __name__ == "__main__":
    unittest.main()

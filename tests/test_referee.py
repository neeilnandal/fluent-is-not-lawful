"""Tests for the real referee. They need python-chess and are skipped without it."""

import importlib.util
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

HAS_CHESS = importlib.util.find_spec("chess") is not None


@unittest.skipUnless(HAS_CHESS, "python-chess not installed (pip install -r requirements.txt)")
class RefereeTest(unittest.TestCase):
    def setUp(self):
        from fluent.referee import ChessReferee

        self.Ref = ChessReferee

    def test_start_position(self):
        r = self.Ref()
        self.assertEqual(len(r.legal_uci()), 20)
        self.assertEqual(r.colour_to_move, "White")
        self.assertEqual(r.result(), "*")

    def test_push_and_history(self):
        r = self.Ref()
        r.push("e2e4")
        self.assertEqual((r.history_uci(), r.colour_to_move, r.ply), (["e2e4"], "Black", 1))

    def test_refuses_illegal_push(self):
        with self.assertRaises(ValueError):
            self.Ref().push("e2e5")

    def test_fools_mate(self):
        r = self.Ref()
        for m in ["f2f3", "e7e5", "g2g4", "d8h4"]:
            r.push(m)
        self.assertTrue(r.is_over())
        self.assertEqual((r.result(), r.termination()), ("0-1", "checkmate"))

    def test_explanations(self):
        r = self.Ref()
        self.assertIn("no move", r.explain(None))
        self.assertIn("no piece on e4", r.explain("e4e5"))
        self.assertIn("belongs to your opponent", r.explain("e7e5"))
        self.assertIn("pawn on e2 cannot move to e5", r.explain("e2e5"))

    def test_promotion_explanation(self):
        r = self.Ref("8/4P3/8/8/8/8/k7/4K3 w - - 0 1")
        self.assertIn("e7e8q", r.explain("e7e8"))

    def test_pin_and_check_explanations(self):
        # White bishop on e2 pinned by black rook on e8 against king on e1.
        pinned = self.Ref("4r2k/8/8/8/8/8/4B3/4K3 w - - 0 1")
        self.assertIn("leave your king in check", pinned.explain("e2d3"))
        # White king in check from rook on e8; knight move does not help.
        check = self.Ref("4r2k/8/8/8/8/8/8/1N2K3 w - - 0 1")
        self.assertIn("does not get it out of check", check.explain("b1c3"))


if __name__ == "__main__":
    unittest.main()

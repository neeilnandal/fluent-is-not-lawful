import sys
import unittest
from dataclasses import fields
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from fluent import conditions, parsing, prompts  # noqa: E402


class ParseReplyTest(unittest.TestCase):
    def test_bare_move_is_strict_and_lenient(self):
        p = parsing.parse_reply("  e2e4\n", cot=False)
        self.assertEqual((p.strict, p.lenient), ("e2e4", "e2e4"))

    def test_move_inside_sentence_is_lenient_only(self):
        p = parsing.parse_reply("I will play e2e4 here.", cot=False)
        self.assertIsNone(p.strict)
        self.assertEqual(p.lenient, "e2e4")

    def test_short_answer_takes_first_move(self):
        self.assertEqual(parsing.parse_reply("g1f3 or e2e4", cot=False).lenient, "g1f3")

    def test_san_is_unreadable(self):
        p = parsing.parse_reply("Nf3", cot=False)
        self.assertEqual((p.strict, p.lenient), (None, None))

    def test_promotion(self):
        self.assertEqual(parsing.parse_reply("e7e8q", cot=False).strict, "e7e8q")

    def test_no_match_inside_longer_token(self):
        self.assertIsNone(parsing.parse_reply("xe2e4y", cot=False).lenient)

    def test_uppercase_is_lenient_only(self):
        p = parsing.parse_reply("E2E4", cot=False)
        self.assertIsNone(p.strict)
        self.assertEqual(p.lenient, "e2e4")

    def test_cot_uses_last_move_line(self):
        reply = "Option e2e4 is good.\nMOVE: d2d4\nActually...\nMOVE: **g1f3**"
        self.assertEqual(parsing.parse_reply(reply, cot=True).lenient, "g1f3")

    def test_cot_falls_back_to_last_token(self):
        self.assertEqual(parsing.parse_reply("e2e4 or maybe d2d4", cot=True).lenient, "d2d4")

    def test_classify(self):
        legal = {"e2e4", "d2d4"}
        self.assertEqual(parsing.classify("e2e4", legal), parsing.LEGAL)
        self.assertEqual(parsing.classify("e2e5", legal), parsing.READABLE_ILLEGAL)
        self.assertEqual(parsing.classify(None, legal), parsing.UNREADABLE)


class ConditionDesignTest(unittest.TestCase):
    """Each condition changes one thing against the one before it (dossier section 9)."""

    def diff(self, a, b):
        ca, cb = conditions.get(a), conditions.get(b)
        return {f.name for f in fields(ca) if f.name not in ("id", "label") and getattr(ca, f.name) != getattr(cb, f.name)}

    def test_a1_removes_only_the_list(self):
        self.assertEqual(self.diff("H0", "A1"), {"show_legal_moves"})

    def test_a2_swaps_board_for_history(self):
        self.assertEqual(self.diff("A1", "A2"), {"show_fen", "show_history"})

    def test_a3_adds_cot_and_its_budget(self):
        self.assertEqual(self.diff("A1", "A3"), {"cot", "options"})

    def test_a4_adds_only_the_retry(self):
        self.assertEqual(self.diff("A3", "A4"), {"on_illegal"})

    def test_self_play_differs_only_in_opponent(self):
        self.assertEqual(self.diff("H0", "H0-self"), {"opponent"})

    def test_thesis_budget_kept_in_h0(self):
        self.assertEqual(conditions.get("H0").options["num_predict"], 10)
        self.assertEqual(conditions.get("H0").max_plies, 200)

    def test_unknown_condition(self):
        with self.assertRaises(ValueError):
            conditions.get("Z9")


class PromptTest(unittest.TestCase):
    FEN = "rnbqkbnr/pppppppp/8/8/4P3/8/PPPP1PPP/RNBQKBNR b KQkq - 0 1"

    def build(self, cid):
        return prompts.build_prompt(
            conditions.get(cid), colour="Black", fen=self.FEN, legal_uci=["e7e5", "d7d5"], history_uci=["e2e4"]
        )

    def test_h0_has_board_and_list(self):
        _, p = self.build("H0")
        self.assertIn(self.FEN, p)
        self.assertIn("e7e5, d7d5", p)
        self.assertNotIn("Moves so far", p)

    def test_a1_has_board_not_list(self):
        _, p = self.build("A1")
        self.assertIn(self.FEN, p)
        self.assertNotIn("e7e5, d7d5", p)

    def test_a2_has_history_not_board(self):
        _, p = self.build("A2")
        self.assertNotIn(self.FEN, p)
        self.assertIn("1. e2e4", p)
        self.assertIn("You are playing Black", p)

    def test_cot_prompts_ask_for_move_line(self):
        system, p = self.build("A3")
        self.assertIn("MOVE:", system)
        self.assertIn("MOVE:", p)

    def test_prompts_state_the_real_rule(self):
        for cid in conditions.CONDITIONS:
            _, p = self.build(cid)
            self.assertIn("a random legal move is played for you", p)
            self.assertNotIn("game will finish", p)
        _, p4 = self.build("A4")
        self.assertIn("one more try", p4)

    def test_retry_prompt_carries_reason(self):
        _, p = self.build("A4")
        r = prompts.build_retry_prompt(p, "e7e4", "the pawn on e7 cannot move to e4.", cot=True)
        self.assertTrue(r.startswith(p))
        self.assertIn("rejected e7e4: the pawn on e7 cannot move to e4.", r)

    def test_history_format(self):
        self.assertEqual(prompts.format_history(["e2e4", "e7e5", "g1f3"]), "1. e2e4 e7e5 2. g1f3")
        self.assertIn("starting position", prompts.format_history([]))


if __name__ == "__main__":
    unittest.main()

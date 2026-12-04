import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from fakes import FakeReferee, FakeReply, FirstLegalOpponent, ScriptedLLM  # noqa: E402
from fluent import conditions, summary  # noqa: E402
from fluent.runner import EventLog, GameRunner, RunAborted, completed_games, llm_outcome  # noqa: E402


class RunnerTestBase(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self.tmp.name)
        self.events_path = self.dir / "events.jsonl"
        self.log = EventLog(self.events_path)

    def tearDown(self):
        self.log.close()
        self.tmp.cleanup()

    def runner(self, cid, replies, end_after=4, result="1-0", seed=7):
        self.llm = ScriptedLLM(replies)
        return GameRunner(
            conditions.get(cid),
            self.llm,
            FirstLegalOpponent(),
            lambda: FakeReferee(end_after=end_after, result=result),
            self.log,
            seed=seed,
        )

    def events(self, kind=None):
        self.log._fh.flush()
        evs = [json.loads(line) for line in self.events_path.read_text().splitlines() if line]
        return [e for e in evs if kind is None or e["type"] == kind]


class RunnerTest(RunnerTestBase):
    def test_legal_reply_is_played(self):
        self.runner("H0", ["b2b3"]).play_game(0)
        llm_moves = [m for m in self.events("move") if m["by"] == "llm"]
        self.assertTrue(llm_moves)
        self.assertTrue(all(m["uci"] == "b2b3" and m["source"] == "model" for m in llm_moves))
        self.assertTrue(all(a["class"] == "legal" for a in self.events("attempt")))

    def test_llm_white_on_even_games_black_on_odd(self):
        r = self.runner("H0", ["b2b3"])
        r.play_game(0)
        r.play_game(1)
        first = {g: [m for m in self.events("move") if m["game"] == g][0] for g in (0, 1)}
        self.assertEqual(first[0]["by"], "llm")
        self.assertEqual(first[1]["by"], "opponent")

    def test_unreadable_reply_gets_random_swap(self):
        self.runner("H0", ["Knight to f3"]).play_game(0)
        attempts = self.events("attempt")
        self.assertTrue(all(a["class"] == "unreadable" and a["reason"] for a in attempts))
        llm_moves = [m for m in self.events("move") if m["by"] == "llm"]
        self.assertTrue(all(m["source"] == "random_swap" for m in llm_moves))
        self.assertTrue(all(m["uci"] in FakeReferee.LEGAL for m in llm_moves))

    def test_readable_illegal_is_separated_from_unreadable(self):
        self.runner("A1", ["h7h8"]).play_game(0)
        self.assertTrue(all(a["class"] == "readable_illegal" for a in self.events("attempt")))

    def test_strict_reading_logged_alongside(self):
        self.runner("H0", ["I play b2b3"]).play_game(0)
        a = self.events("attempt")[0]
        self.assertEqual((a["class"], a["strict_class"]), ("legal", "unreadable"))

    def test_a4_retry_carries_reason_and_can_rescue(self):
        self.runner("A4", ["MOVE: h7h8", "MOVE: c2c3"], end_after=1).play_game(0)
        attempts = self.events("attempt")
        self.assertEqual([a["attempt"] for a in attempts], [1, 2])
        self.assertIn("h7h8 is not legal here.", self.llm.calls[1]["prompt"])
        self.assertEqual(self.events("move")[0]["source"], "model_retry")

    def test_a4_failed_retry_falls_back_to_swap(self):
        self.runner("A4", ["MOVE: h7h8"], end_after=1).play_game(0)
        self.assertEqual(self.events("move")[0]["source"], "random_swap")

    def test_no_retry_outside_a4(self):
        self.runner("A3", ["MOVE: h7h8"], end_after=1).play_game(0)
        self.assertEqual(len(self.events("attempt")), 1)

    def test_cap_gives_unfinished_not_draw(self):
        r = self.runner("H0-self", ["a2a3"], end_after=None)
        s = r.play_game(0)
        self.assertEqual((s.result, s.termination, s.plies, s.llm_outcome), ("*", "half_move_cap", 200, "unfinished"))
        self.assertTrue(all(m["by"] == "llm" for m in self.events("move")))

    def test_swaps_are_reproducible_from_the_seed(self):
        self.runner("H0", ["??"], end_after=10, seed=11).play_game(3)
        first = [m["uci"] for m in self.events("move")]
        self.log.close()
        self.events_path.unlink()
        self.log = EventLog(self.events_path)
        self.runner("H0", ["??"], end_after=10, seed=11).play_game(3)
        self.assertEqual(first, [m["uci"] for m in self.events("move")])

    def test_repeated_model_errors_abort_the_run(self):
        r = self.runner("H0", [FakeReply("", error="ConnectionRefused")], end_after=20)
        with self.assertRaises(RunAborted):
            r.play_game(0)

    def test_single_error_is_logged_and_swapped(self):
        r = self.runner("H0", [FakeReply("", error="Timeout"), "b2b3"], end_after=3)
        r.play_game(0)
        self.assertEqual(self.events("attempt")[0]["class"], "error")

    def test_resume_skips_finished_games(self):
        r = self.runner("H0", ["b2b3"])
        r.run(2)
        self.log._fh.flush()
        self.assertEqual(completed_games(self.events_path), {0, 1})
        r.run(3, skip=completed_games(self.events_path))
        self.assertEqual(sorted(g["game"] for g in self.events("game")), [0, 1, 2])

    def test_needs_opponent(self):
        with self.assertRaises(ValueError):
            GameRunner(conditions.get("H0"), ScriptedLLM(["a"]), None, FakeReferee, self.log)

    def test_outcome_from_model_side(self):
        self.assertEqual(llm_outcome("1-0", "White"), "win")
        self.assertEqual(llm_outcome("1-0", "Black"), "loss")
        self.assertEqual(llm_outcome("0-1", "Black"), "win")
        self.assertEqual(llm_outcome("1/2-1/2", "White"), "draw")
        self.assertEqual(llm_outcome("*", "White"), "unfinished")
        self.assertEqual(llm_outcome("1-0", "both"), "decisive")


class SummaryTest(RunnerTestBase):
    def test_summary_counts(self):
        # Game 0: model is White, legal. Game 1: model is Black, unreadable -> swaps.
        GameRunner(conditions.get("H0"), ScriptedLLM(["b2b3"]), FirstLegalOpponent(),
                   lambda: FakeReferee(end_after=4, result="1-0"), self.log).play_game(0)
        GameRunner(conditions.get("H0"), ScriptedLLM(["nonsense"]), FirstLegalOpponent(),
                   lambda: FakeReferee(end_after=4, result="1-0"), self.log).play_game(1)
        # A half-written game 2 (crash) must be ignored.
        self.log.write({"type": "attempt", "game": 2, "attempt": 1, "class": "legal", "seconds": 1})
        self.log._fh.flush()
        (self.dir / "manifest.json").write_text(json.dumps(
            {"run_id": "t", "condition": {"id": "H0"}, "llm": {"model": "fake", "digest": "sha256:x"}}))

        row = summary.summarise_run(self.dir)
        self.assertEqual(row["games"], 2)
        self.assertEqual((row["win"], row["loss"]), (1, 1))
        self.assertEqual(row["model_turns"], 4)
        self.assertEqual(row["first_legal_pct"], 50.0)
        self.assertEqual(row["first_unreadable_pct"], 50.0)
        self.assertEqual(row["random_swaps"], 2)

        dropped = summary.drop_incomplete_games(self.events_path)
        self.assertEqual(dropped, 1)
        self.assertEqual(completed_games(self.events_path), {0, 1})


if __name__ == "__main__":
    unittest.main()

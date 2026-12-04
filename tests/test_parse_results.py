import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "analysis"))

from parse_results import parse  # noqa: E402

SAMPLE = """LLM MISTRAL:7B  TEMP;0.8   2 RUNS   23-04-26   18;01 (RERUN)
index,Game,Result
0,1,*
1,2,1/2-1/2


LLM QWEN2.5 TEMP:0.2 2 RUNS 23-04-26 13:28
index,Game,Result
0,1,1-0
1,2,0-1
"""


class ParseResultsTest(unittest.TestCase):
    def setUp(self):
        self.games = parse(SAMPLE)

    def test_counts_games_and_blocks(self):
        self.assertEqual(len(self.games), 4)
        self.assertEqual({g.block for g in self.games}, {1, 2})

    def test_maps_pgn_results(self):
        self.assertEqual([g.outcome for g in self.games], ["unfinished", "draw", "white_win", "black_win"])

    def test_reads_header_fields(self):
        first = self.games[0]
        self.assertEqual(first.model, "mistral:7b")
        self.assertEqual(first.temperature, 0.8)
        self.assertEqual(first.declared_runs, 2)
        self.assertEqual(first.date, "2026-04-23")
        self.assertEqual(first.time, "18:01")
        self.assertTrue(first.rerun)

    def test_temperature_is_not_read_as_clock_time(self):
        self.assertEqual(self.games[2].time, "13:28")

    def test_recovered_log_totals(self):
        games = parse((ROOT / "recovered" / "CHESS_MOVES.txt").read_text(encoding="utf-8"))
        self.assertEqual(len(games), 340)
        self.assertEqual(max(g.block for g in games), 16)
        self.assertEqual(sum(g.outcome == "unfinished" for g in games), 168)


if __name__ == "__main__":
    unittest.main()

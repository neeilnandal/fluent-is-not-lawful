# Fluent is not lawful

**When a language model follows the rules, how much of that comes from the model, and how much from the scaffolding around it?**

An independent follow-up study to my MSc thesis on large language models playing chess, testing the next experiments I committed to publicly in November 2026.

Neeil Nandal · MSc Computer Science & Artificial Intelligence, Leiden University (LIACS), 2026
Thesis: *Analysing the intelligence of AI LLMs in the game of Chess*, supervised by Dr Mike Preuss and Dr Matthias Müller-Brockhausen.

## The question

Models that sound sure still break rules. In my thesis, four open models made illegal chess moves, and prompt changes including chain-of-thought reduced them. But the test set-up also handed each model the board and the full list of legal moves, and a referee replaced any illegal move. This study separates those supports: it removes them one at a time, then tests chain-of-thought and a referee that explains its rejections, so each one's contribution can be measured on its own. Chess is the test bed because every move is either legal or not; the question matters wherever an AI agent must follow written rules.

---

## What this repository is

This repository has three layers, kept strictly apart:

| Layer | What it holds | Status |
|---|---|---|
| **Historical** (Feb–May 2026) | The surviving thesis artefacts, unchanged, with checksums: `recovered/` | Complete |
| **Re-analysis** (Dec 2026) | Code that parses the original results log and reproduces the thesis's win/draw figures: `analysis/`, `data/`, `results/` | Complete |
| **New research** (Dec 2026) | A rebuilt, tested harness and new runs, labelled as new: `src/`, `runs/` | v1 complete (7 Dec 2026) |

Thesis results always come from the original runs and are cited to the thesis. Results produced by code in this repository are reported separately and are never presented as thesis results.

The full audit of the thesis, including every discrepancy found and how it is handled, is in **[docs/RECONSTRUCTION_DOSSIER.md](docs/RECONSTRUCTION_DOSSIER.md)**. Where the surviving records are silent, the work rests on stated working assumptions (dossier section 11), not on guesses presented as fact.

## What the thesis found

Four open models (Llama 3.2, DeepSeek-R1, Qwen 2.5 and Mistral 7B, run locally through Ollama; exact model tags were not recorded) played chess through a Python wrapper. A python-chess referee supplied the legal moves and replaced any illegal reply with a random legal move, so no illegal move reached the board.

- **Illegal moves were common.** The thesis reports 11–16% illegal moves per model, falling to 2–4% after prompt changes including chain-of-thought (thesis Figure 12). The raw counts behind these figures did not survive.
- **Decisive results were rare.** Most games were drawn or stopped unfinished; Qwen 2.5 drew every game.
- **Stockfish won every game** against every model (thesis Figure 14).

## What the re-analysis adds

The original results log (`recovered/CHESS_MOVES.txt`, 340 games) shows that **168 games (49%) were stopped unfinished**, not drawn by the rules of chess. The thesis's draw rates of 80–100% are reproduced exactly only when unfinished games are counted as draws.

```
python analysis/parse_results.py       # recovered log -> data/original_results_tidy.csv
python analysis/summarise_results.py   # per-block summary + Figure 10 reconciliation -> results/
python -m unittest discover -s tests   # all tests (referee tests need python-chess)
```

Requires Python 3.10 or later; the re-analysis uses the standard library only.

## What the new runs found (v1, 5–7 December 2026)

These are new results from this repository's harness, not thesis results. Two open models ran locally through Ollama: **Llama 3.2 3B** (`llama3.2:3b`, digest `a80c4f17acd5…`) and **Qwen 2.5 7B** (`qwen2.5:7b`, digest `845dbda0ea48…`), against **Stockfish 19 at Skill Level 0**. In total: 205 games (200 against Stockfish, 5 in self-play) and about 5,300 logged model turns, plus 642 retries, with every prompt and reply in `runs/`.

**Headline: the rules lived in the scaffolding.** Given the board and the list of legal moves, both models looked largely lawful. Without the list, most of that legality disappeared, even for the model whose answers stayed perfectly well-formed.

| Model | Condition | Games | Legal on first try (harness, UCI only) | Legal in any notation | Readable move but illegal |
|---|---|---|---|---|---|
| Llama 3.2 3B | **H0** board + legal-move list | 30 | 58.0% | 60.5% | 21.5% |
| Llama 3.2 3B | **A1** board only | 30 | 3.6% | 27.2% | 11.3% |
| Llama 3.2 3B | **A2** move history only | 30 | 7.9% | 29.6% | 25.2% |
| Llama 3.2 3B | **A3** board + chain-of-thought | 30 | 8.3% | 19.8% | 26.8% |
| Llama 3.2 3B | **A4** as A3 + one retry with the referee's reason | 30 | 6.3% | 17.4% | 32.0% |
| Qwen 2.5 7B | **H0** board + legal-move list | 20 | 88.6% | 88.6% | 11.2% |
| Qwen 2.5 7B | **A1** board only | 20 | 8.4% | 8.4% | 80.3% |
| Qwen 2.5 7B | **A3** board + chain-of-thought | 10 | 10.2% | 18.5% | 39.3% |

*"Legal in any notation"* re-reads replies written in standard algebraic notation (`e4`, `Nf3`) or a hybrid (`Nb1c3`) against the logged position (`analysis/format_vs_legality.py`). The harness itself accepts only the requested UCI format; both readings come from the same logs.

What the runs show:

1. **Take the list away and legality collapses.** Llama 3.2 3B fell from 60% to 27% legal in any notation; Qwen 2.5 7B fell from 89% to 8%.
2. **Fluent is not lawful.** Without the list, 89% of Qwen's replies were still well-formed UCI moves, but only 8% were legal. The larger model kept its format and lost the rules. For the 3B model, part of the apparent drop was format: about a quarter of its board-only replies were legal moves in the wrong notation.
3. **Chain-of-thought did not restore legality.** For Llama 3.2 3B, legality in any notation was lower with reasoning (20%) than without (27%); for Qwen 2.5 7B it rose from 8% to 18%, still far below the 89% the list gave. Reasoning also loosened the answer format: in A3, half or more of replies broke format (65% for Llama, 51% for Qwen).
4. **Telling the model why it was wrong rarely helped.** In A4, only 5.4% of retries after format feedback, and 4.1% after illegal-move feedback, produced a legal move (642 retries).
5. **The board helped little beyond the move history.** For Llama 3.2 3B, board only (27%) and history only (30%) were about the same.
6. **Unfinished games come from self-play, not from the models.** All 200 games against Stockfish ended in checkmate. All 5 thesis-style self-play games (H0-self, Llama 3.2 3B) reached the 200 half-move cap unfinished, matching the pattern in the original thesis log, where 49% of games were unfinished. In self-play, legality (53%) was close to H0 against Stockfish (58%).

**Limits.** Two small open models, one seed, temperature 0.9, 10–30 games per condition, CPU inference. Qwen 2.5 7B ran H0, A1 and A3 only, and its A3 has 10 games. Because illegal replies are replaced by random legal moves, positions differ between conditions. These results describe these runs; they are not general claims about LLMs. Every model won zero games, which is expected against Stockfish.

**Relation to the thesis.** The thesis reported 11–16% illegal moves falling to 2–4% after prompt changes including chain-of-thought (Figure 12, as reported; the raw counts did not survive). That set-up always supplied the legal-move list, which these runs show carried most of the rule-following. The thesis's Llama 3.2 runs did not record a model tag, so its figures and these are not directly comparable.

Run tables: `results/new_runs_summary.csv` (`fluent summarise`) and `results/format_vs_legality.csv`.

**Next (v1.1, planned 20 Dec 2026):** Qwen 2.5 7B on A2 and A4; unfinished self-play games scored by Stockfish; more seeds.

## The experiments

Every condition plays Stockfish at a low level and changes one thing against the thesis-like set-up: no legal-move list; history only, no board; chain-of-thought; and a referee that returns its reason for one retry. Each model reply is stored and classed as unreadable, readable but illegal, or legal. The full design is in section 9 of the dossier.

| Condition | Board (FEN) | Legal-move list | Move history | Reasoning | On an illegal reply |
|---|---|---|---|---|---|
| **H0** thesis-like | Yes | Yes | No | Short answer (10 tokens) | Random legal move |
| **A1** no list | Yes | No | No | Short answer | Random legal move |
| **A2** history only | No | No | Yes | Short answer | Random legal move |
| **A3** chain-of-thought | Yes | No | No | Step by step (512 tokens), final `MOVE:` line | Random legal move |
| **A4** retry | Yes | No | No | As A3 | Referee's reason, one retry, then random |
| **H0-self** | as H0, in self-play | | | | Reconstruction check of the thesis runner |

A unit test checks that each condition differs from its neighbour in exactly the parts listed here.

### How the harness measures

- **Three classes per reply.** *Unreadable* (no UCI move found), *readable but illegal*, *legal*. Errors from the model server are a fourth, separate class and never count as illegal moves.
- **Two readings per reply.** The thesis harness accepted a reply only if it was exactly a move; that strict reading is logged next to the lenient one the harness acts on, so both counts come from the same data.
- **Unfinished is not a draw.** Games stopped at the 200 half-move cap are recorded as `*` / unfinished.
- **Honest prompts.** Each prompt states what really happens after an illegal reply.
- **Everything is logged.** Every prompt, reply, timing and move source (model, retry, random swap, engine) goes to `runs/<run>/events.jsonl`; the model digest, Stockfish settings, prompt version, seed and git commit go to `manifest.json`. Random swaps are seeded per game.

## Running the experiments

Needs Python 3.10+, [Ollama](https://ollama.com) and a Stockfish binary.

```
pip install -e .                       # installs python-chess and the `fluent` command
ollama pull llama3.2:3b
fluent check --stockfish $(which stockfish)              # python-chess, Ollama, model digest, Stockfish
fluent pilot --condition A3 --stockfish $(which stockfish)   # times one game, projects run lengths
fluent run   --condition H0 --games 30 --stockfish $(which stockfish)
fluent summarise                        # one row per run -> results/new_runs_summary.csv
```

Then separate wrong format from illegal moves (re-reads every logged reply against its logged position; the harness's own figures are unchanged):

```
python analysis/format_vs_legality.py   # -> results/format_vs_legality.csv
```

The strict-reading column (`strict_legal_pct`) applies only to short-answer conditions (H0, A1, A2): a chain-of-thought reply always contains reasoning text, so it can never be "only a move".

Runs resume where they stopped: rerun the same command and finished games are skipped (a game cut off mid-way is discarded and replayed). Without installing, use `PYTHONPATH=src python -m fluent ...`.

## Repository layout

```
recovered/   original thesis artefacts, unchanged (see recovered/MANIFEST.md)
analysis/    parsing and reconciliation code for the original log
data/        tidy table of the 340 original games
results/     per-block summary, Figure 10 reconciliation, and new-run summaries
src/fluent/  the new harness: conditions, prompts, parsing, referee, players, runner, summary, CLI
runs/        new run logs (events.jsonl + manifest.json per run)
docs/        reconstruction dossier
tests/       unit tests (python -m unittest discover -s tests)
```

## Licence

Code: MIT. The thesis itself is published by Leiden University; it is cited here, not redistributed.

## Methodology, Reproducibility & Tooling Disclosure

I formulated the research questions, designed the evaluation methodology, executed all runs locally, and reviewed every change prior to commit. Every metric reported in this README is deterministically computed from logged transcripts in `runs/` via the scripts in `analysis/` and verified by the test suite. No scores, labels, or numbers were generated or estimated by a language model. Claude (Anthropic) was used as a development assistant to draft harness scaffolding, unit tests, and documentation, and to assist in auditing the recovered thesis files for consistency. The original thesis (Leiden University, 2026) and its recovered files remain unaltered.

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
| **New research** (Dec 2026) | A rebuilt, tested harness and new runs, labelled as new | In progress |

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

## The experiments

Every condition plays Stockfish at a low level and changes one thing against the thesis-like set-up: no legal-move list; history only, no board; chain-of-thought; and a referee that returns its reason for one retry. Each model reply is stored and classed as unreadable, readable but illegal, or legal. The full design is in section 9 of the dossier; results will appear here as each condition completes.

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

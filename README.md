# llm-chess-referee

**Do language models follow the rules when they sound sure? A reconstruction of my MSc thesis on LLMs playing chess, and the experiments that come next.**

Neeil Nandal · MSc Computer Science & Artificial Intelligence, Leiden University (LIACS), 2026
Thesis: *Analysing the intelligence of AI LLMs in the game of Chess*, supervised by Dr Mike Preuss and Dr Matthias Müller-Brockhausen.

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
python -m unittest discover -s tests   # 5 tests
```

Requires Python 3.10 or later; the re-analysis uses the standard library only.

## What comes next

The recovered harness already gave each model the board position and the full list of legal moves. The next experiments therefore remove those supports one at a time, to measure how much of the models' rule-following came from the scaffolding rather than the model, and test chain-of-thought and a referee that explains its rejection. The design is in section 9 of the dossier.

## Repository layout

```
recovered/   original thesis artefacts, unchanged (see recovered/MANIFEST.md)
analysis/    parsing and reconciliation code
data/        tidy table of the 340 original games
results/     per-block summary and Figure 10 reconciliation
docs/        reconstruction dossier
tests/       unit tests for the parser
```

## Licence

Code: MIT. The thesis itself is published by Leiden University; it is cited here, not redistributed.

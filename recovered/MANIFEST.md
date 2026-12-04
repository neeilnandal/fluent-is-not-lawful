# Recovered thesis artefacts

These files are the surviving working materials of the MSc thesis, added unchanged in December 2026. They are evidence, not maintained code: the notebook needs Google Colab and is kept exactly as it was run.

| File | What it is | Date evidence | SHA-256 |
|---|---|---|---|
| `CHESS_MOVES.txt` | Hand-assembled results log: 16 blocks, 340 games (PGN results) | Block headers 19 Apr to 1 May 2026 | `a79d983a4a4c7e95fbae8b9b639b0010d1d31d875b6237713935f800d5452ced` |
| `ollama_chess.ipynb` | Colab notebook (T4 GPU): Ollama set-up, chess wrapper, one self-play game | Output timestamp 13 Apr 2026 17:29 | `a11eb4c2bf27254dcdc8b70ec6d5eea1c4f09dc0d8bee16840b982758a0f9828` |
| `ollama_chess.py` | Colab's `.py` export of the notebook (contains `!` shell lines; not runnable as plain Python) | Same as notebook | `1dcecd662312117a25156ce217fdf3cc36980be2786097996d7434954ecf5034` |
| `notebook_game_log_2026-04-13.txt` | The notebook's saved output, extracted verbatim: one game, 341 half-moves, 59 random fallbacks, drawn | 13 Apr 2026 | `facaaa1cbdea3a9563144880f95cce72a6657b0462c0d6786f1050b382458e44` |

**Known gaps:** the automated runner that produced `CHESS_MOVES.txt`, the chain-of-thought prompt, any illegal-move counts, and the Stockfish and LLM-vs-LLM game records were not recovered. See `docs/RECONSTRUCTION_DOSSIER.md`, sections 2 and 10.

**Not included:** the thesis PDF (published by Leiden University) and the private progress-report slides, which are cited in the dossier.

# Research Reconstruction Dossier

**MSc thesis:** *Analysing the intelligence of AI LLMs in the game of Chess*
**Author:** Neeil Nandal, MSc Computer Science (Artificial Intelligence), LIACS, Leiden University
**Supervisors:** Dr Mike Preuss (first), Dr Matthias Müller-Brockhausen (second)
**Thesis PDF dated:** 19 May 2026 (PDF creation date 19 May 2026, 23 pages)
**Dossier prepared:** 4 December 2026
**Purpose:** establish what the thesis did, what evidence survives, where the records disagree, and which parts can be rebuilt. Historical research (Feb to May 2026) is kept strictly apart from proposed new research (Dec 2026 onwards).

---

## 0. Findings in brief

1. **The thesis's headline numbers can be traced, but only partly.** The win/draw percentages in Figure 10 come from a recovered results log (340 games). The illegal-move percentages in Figure 12 (11–16% falling to 2–4%) have **no surviving raw data and no counting code**.
2. **About half of the logged games never finished.** 168 of 340 games end with `*` (stopped before the rules ended them). The thesis's draw rates (80–100%) reproduce only if these unfinished games are counted as draws. Games drawn by the rules of chess are 124 of 340 (36%).
3. **The recovered harness already gave the model the full board (FEN) and the complete list of legal moves.** Two of the three "next experiments" announced on LinkedIn on 3 Nov 2026 (give the board; give the legal-move list) were therefore already part of at least one thesis version. The honest next step is to *remove* those supports and measure what each one contributed.
4. **The model used in the recovered code is a community upload** (`GandalfBaum/llama3.2-claude3.7:latest`), not Ollama's official `llama3.2` tag. Which model produced the logged "Llama 3.2" games is unknown.
5. **Nothing found contradicts the qualitative findings:** the models broke chess rules, rarely reached decisive results, and lost to Stockfish. What the evidence cannot yet support is the *precision* of several numbers.

---

## 1. Scope and method

**Audited artefacts:** the thesis PDF; the progress-report slide deck (Feb to May 2026); one Colab notebook and its exported `.py`; the notebook's saved output (one full game); and a hand-assembled results log. The public LIACS copy could not be opened from this session; its identity with the audited PDF must still be confirmed (Q10).

**Method:** every number in the thesis was traced to a source artefact. The results log was parsed by code (`analysis/parse_results.py`, unit-tested) rather than read by eye. Each thesis figure was then reproduced from the log where possible (`analysis/summarise_results.py`).

**Evidence classes used throughout**

| Class | Meaning | Weight |
|---|---|---|
| A | Final, examined record: the thesis PDF | Authoritative for *what was claimed* |
| B | Primary raw artefacts: code, notebook output, results log | Authoritative for *what was run* |
| C | Contemporaneous secondary records: progress slides | Corroborating |
| D | Later author statements: CV, LinkedIn post, synthesis, applications | Must be supported by A or B |
| E | Reconstruction and inference in this dossier | Labelled; never presented as fact |

---

## 2. Evidence inventory

| ID | Artefact | Date evidence | Class | SHA-256 (first 12) | What it establishes |
|---|---|---|---|---|---|
| E1 | Thesis PDF (23 pp.) | PDF created 19 May 2026 | A | `da6e2e8f2343` | Claims, methods as written, Figures 6–15 |
| E2 | `recovered/ollama_chess.ipynb` | Output timestamp 13 Apr 2026 17:29; Colab, T4 GPU | B | `a11eb4c2bf27` | One version of the harness and prompt |
| E3 | `recovered/ollama_chess.py` | Colab export of E2 | B | `1dcecd662312` | Same code as E2 |
| E4 | `recovered/notebook_game_log_2026-04-13.txt` | Extracted from E2's saved output | B | `facaaa1cbdea` | One complete self-play game, 341 half-moves, 59 fallbacks |
| E5 | `recovered/CHESS_MOVES.txt` | Block headers dated 19 Apr to 1 May 2026 | B | `a79d983a4a4c` | 340 game results in 16 blocks |
| E6 | Progress slide deck (40 slides) | Months 1–4, Feb to May 2026 | C | `e5ce938577bc` | Plan, interim results, chart data behind Figures 11–13 |
| E7 | LinkedIn post and "Fluent is not lawful" synthesis | 3 Nov 2026 | D | n/a | Public claims and promised next experiments |

**Not recovered:** the automated multi-game runner that produced E5 (move cap, results table); the chain-of-thought prompt; any illegal-move counts or logs; the Arena/Stockfish bridge script and game records; the LLM-vs-LLM game records; the "per-puzzle JSON logs" planned in the slides.

---

## 3. Provenance timeline

| When | Event | Source |
|---|---|---|
| Feb 2026 (Month 1) | Plan: benchmarks plus chess puzzles, tic-tac-toe/Connect-4, zero-shot vs CoT, JSON logs. Ollama and Stockfish with Arena installed; focus on Qwen 2.5 and Llama 3.2 | E6 slides 2–7 |
| Mar 2026 (Month 2) | Python wrapper built; first runs on Llama 3.2, Qwen 2.5, DeepSeek-R1; Mistral 7B added. Twenty-run tables with per-run temperatures (later thesis Figs 6–9). Arena bridge for Llama vs Stockfish reported as failing ("hallucinating and unable to make moves") | E6 slides 8–18, 26 |
| 13 Apr 2026 | Notebook run: one self-play game, temperature 0.9, community Llama 3.2 derivative, 59 random fallbacks in 341 half-moves | E2, E4 |
| Apr 2026 (Month 3) | "Illegal moves reduced and runs automated." | E6 slide 28 |
| 19–23 Apr 2026 | Automated blocks logged: Llama 3.2 (0.2/0.3/0.5/0.8), DeepSeek-R1, Qwen 2.5, Mistral 7B (0.2/0.5/0.8, one rerun) | E5 |
| 1 May 2026 | Two GPT-4o-mini blocks (20 games), not reported in the thesis | E5 |
| May 2026 (Month 4) | Stockfish and LLM-vs-LLM results appear (Figs 14–15); thesis finalised 19 May | E1, E6 slides 34–40 |

**Scope drift (E1 vs E6):** the original plan covered general benchmarks, chess puzzles and other games. The final thesis is chess-only, built on whole games and self-play. That is a normal narrowing of scope, but it explains why the slides promised artefacts (JSON logs, puzzle set) that never existed.

**Related prior work in the same group:** a 2024–25 LIACS thesis by Boere, Barbero and Preuss, *Exploring LLM intelligence using games*, shares a supervisor and topic. The thesis does not cite it; any preprint should.

---

## 4. Recoverable experimental specification

What the recovered code fixes for certain (class B), what the thesis states (A), and what remains unknown.

| Element | Recovered code (E2/E3) | Thesis (E1) | Status |
|---|---|---|---|
| Runtime | Google Colab, T4 GPU, Ollama server, `ollama` 0.6.1, `python-chess` | Google Colab, Ollama | Confirmed |
| Model | `GandalfBaum/llama3.2-claude3.7:latest` | "Llama3.2 from Meta" | **Conflict (D-01)** |
| Other models | not in code | qwen2.5, deepseek-r1, mistral:7b | Tags and sizes unknown (Q2) |
| Opponent | the same model plays both colours | "each LLM simulated both players … against Ollama LLM/random agent" | Self-play confirmed for E4 |
| Model input | FEN of current position **plus full list of legal moves (UCI)** | "game format, legal moves, and instructions were included" | Confirmed; not highlighted in thesis (D-02) |
| Output budget | `num_predict: 10` tokens, `top_p 0.9`, `temperature 0.9` (hard-coded) | temperatures 0.0–1.0 varied | Temperature was edited per run; budget rules out written reasoning (D-04) |
| Parsing | stripped reply must fully match `^[a-h][1-8][a-h][1-8][qrbn]?$` **and** be in the legal list | — | Confirmed |
| Referee | any non-matching reply → random legal move, printed "Picking a random legal move." | python-chess "acted as a referee" | Confirmed (substitution, no retry) |
| Illegal-move count | **none**: nothing is counted or stored | "computed in each test run by counting" | Not recoverable (D-03) |
| Move cap | none (E4 ran 341 half-moves to a natural draw) | 200 "moves" | Cap lived in the unrecovered runner (D-05) |
| CoT prompt | not present | "prompt changes were introduced" | Not recovered (D-04) |

**Prompt as recovered (verbatim, E3 lines 55–63):**

```
You are a chess grandmaster playing chess.
Current position (FEN): {fen}
Legal moves in UCI format: {legal moves}
Choose exactly one move from the legal moves list. If there is a illegal move, then the game will finish and the other player will be the winner. Do not repeat more than 3 similar moves.
Respond with ONLY the move in UCI format.
No explanation. No extra text.
```

**One measured data point (E4):** in the 13 Apr game, 59 of 341 model replies (17.3%) triggered the fallback, at temperature 0.9 with no CoT. Because the code does not separate unreadable replies from readable-but-illegal moves, this is a *fallback rate*, not an illegal-move rate. It is the same order of magnitude as the thesis's 11–16% "before CoT" values.

---

## 5. Results reconciliation (results log vs thesis Figure 10)

Reproduced by `analysis/summarise_results.py`; full output in `results/summary_by_block.csv`.

| Block | Model | Temp (log label) | Games | White won | Black won | Drawn by rules | Unfinished (`*`) | Thesis-style draw % |
|---|---|---|---|---|---|---|---|---|
| 1 | llama3.2 | 0.3 | 30 | 2 | 4 | 11 | 13 | 80.0 |
| 2 | llama3.2 | 0.3 | 30 | 0 | 2 | 13 | 15 | 93.3 |
| 3 | llama3.2 | 0.2 | 30 | 2 | 4 | 16 | 8 | 80.0 |
| 4 | llama3.2 | 0.5 | 30 | 2 | 3 | 11 | 14 | 83.3 |
| 5 | llama3.2 | 0.8 | 20 | 0 | 4 | 0 | 16 | 80.0 |
| 6 | deepseek-r1 | 0.2 | 20 | 1 | 2 | 0 | 17 | 85.0 |
| 7 | deepseek-r1 | 0.8 | 20 | 0 | 1 | 0 | 19 | 95.0 |
| 8 | deepseek-r1 | 0.5 | 20 | 1 | 0 | 0 | 19 | 95.0 |
| 9 | qwen2.5 | 0.2 | 20 | 0 | 0 | 20 | 0 | 100.0 |
| 10 | qwen2.5 | 0.8 | 20 | 0 | 0 | 20 | 0 | 100.0 |
| 11 | mistral:7b | 0.2 | 20 | 1 | 3 | 15 | 1 | 80.0 |
| 12 | mistral:7b | 0.8 | 20 | 2 | 5 | 3 | 10 | 65.0 |
| 13 | mistral:7b | 0.5 | 20 | 2 | 2 | 9 | 7 | 80.0 |
| 14 | mistral:7b | 0.8 (rerun) | 20 | 2 | 1 | 0 | 17 | 85.0 |
| 15 | gpt-4o-mini | n/a | 10 | 1 | 0 | 6 | 3 | 90.0 |
| 16 | gpt-4o-mini | n/a | 10 | 0 | 1 | 0 | 9 | 90.0 |
| **All** | | | **340** | **16** | **32** | **124** | **168** | |

**Which block reproduces each Figure 10 bar** (Figure "WIN" = Black won, "LOSS" = White won, "DRAW" = drawn + unfinished):

| Figure 10 bar | Reproduced by | Label agrees? |
|---|---|---|
| Llama 3.2 @ 0.2 | Block 3 (0.2) and, identically, Block 1 (0.3) | Yes |
| Llama 3.2 @ 0.8 | **Block 4, labelled 0.5** | **No (D-07)** |
| DeepSeek-R1 @ 0.2 / 0.8 | Blocks 6 / 7 (n = 20, not 30) | Yes |
| Mistral 7B @ 0.2 | Block 11 | Yes |
| Mistral 7B @ 0.8 | Block 14, the **rerun**; Block 12 not reported | Yes (D-08) |
| Qwen 2.5 @ 0.2 / 0.8 | Blocks 9 / 10 | Yes |

**What the log says in plain terms:** across the 320 thesis-model games, 46 (14%) ended in a win for either colour, 118 (37%) in a draw by the rules, and 156 (49%) were stopped unfinished. DeepSeek-R1 games almost never finished (55 of 60), while every Qwen 2.5 game was a genuine draw.

---

## 6. Discrepancy register

Severity: **High** = affects a headline claim; **Medium** = affects a figure or method description; **Low** = presentation.

| ID | Finding | Evidence | Severity | Resolution / action |
|---|---|---|---|---|
| D-01 | Model identity: code uses community upload `GandalfBaum/llama3.2-claude3.7`, thesis says Meta's Llama 3.2 | E3 l.33–36 vs E1 §3 | High | Ask which tag produced Blocks 1–5 (Q1). New work uses the official tag and records the exact digest |
| D-02 | The harness gave the model the FEN and the full legal-move list; the thesis does not make this explicit, and LinkedIn presents "give the board" and "give the legal moves" as future experiments | E3 l.44–58; E7 | High | Reframe next steps as ablations (§9). Do not edit the old post; explain in the v1.1 post |
| D-03 | Illegal-move rates (Fig 12) have no raw data; recovered code counts nothing and merges unreadable replies with illegal moves | E1 Fig 12; E3 l.79–95 | High | Cite Fig 12 only as "reported in the thesis". New harness logs three separate outcomes per reply (Q4) |
| D-04 | CoT prompt not recovered; recovered budget of 10 output tokens leaves no room for written reasoning, so CoT runs used another version | E3 l.74; E1 §3.1 | High | Rebuild CoT with an adequate budget and a fixed answer line; label it new |
| D-05 | Unfinished games counted as draws: Fig 10 reproduces only if the 168 `*` games are draws; the thesis states the move-limit rule only for LLM-vs-LLM games | E5; E1 p.15, p.19 | High | Report unfinished separately. Rephrase "80% draws" claims |
| D-06 | "Additional 30 test runs … for each LLM": the log has 30 only for Llama 3.2 at 0.2/0.3/0.5; 20 for the rest | E1 p.15; E5 | Medium | State actual n per condition |
| D-07 | Fig 10 "Llama 3.2 @ 0.8" matches the block labelled 0.5 (n=30); the 0.8 block (n=20) gives 20% Black wins, 0 draws by rules | E5 Blocks 4–5 | Medium | Ask which label is right (Q7); flag in README |
| D-08 | Mistral 7B @ 0.8 was run twice; the figure uses the rerun (15% decisive); the first run (35% decisive) is unreported, no reason recorded | E5 Blocks 12, 14 | Medium | Disclose both; record the reason if known (Q6) |
| D-09 | In self-play, "win" and "loss" are the same game; Fig 10 maps WIN to Black, Fig 11 maps WIN to White. Neither measures a model's strength | E1 Figs 10–11; E3 game loop | Medium | Use an external opponent (Stockfish) in new work; report by colour only for self-play |
| D-10 | Fig 6(b) repeats Fig 6(a) (runs 1–10 shown twice); slide 12 holds the real runs 11–20. Fig 11 shows Llama 6 W / 3 L / 11 D (9 decisive) vs text "8 runs out of 20" and slides (6 White, 2 Black wins) | E1 p.11, p.16; E6 slides 11–12 | Medium | Erratum note in README; use the slide tables for runs 11–20 |
| D-11 | Fig 13 plots move counts labelled as percentages (slide 36: 23, 100, 45, 73 …); two averages equal exactly 100, the cap value | E1 p.18; E6 slides 35–36 | Medium | Source data not recovered; treat as indicative |
| D-12 | Fig 15 text says "about 80%" draws; the table sums to 53 of 60 (88%), including move-limit draws | E1 p.19 | Low | Use "53 of 60" |
| D-13 | Stockfish (Fig 14, 10–0 per model) and LLM-vs-LLM (Fig 15) have no surviving records; a March slide reports the Arena bridge failing | E1; E6 slide 26 | Medium | Ask for Arena PGNs (Q8); cite as thesis-reported |
| D-14 | Prompt tells the model an illegal move ends the game, but the code substitutes a random move; it asks the model to avoid repetition without giving it any move history (FEN carries none); a system prompt ("game result predictor") is defined but never sent | E3 l.46–63, 66–76 | Medium | New prompts must describe the real rules of the harness |
| D-15 | **Hypothesis:** if DeepSeek-R1 ran with the 10-token budget, its replies would open with a thinking block and almost never parse, so its games would be near-random, consistent with 55 of 60 unfinished | E3 l.74; E5 Blocks 6–8 | Medium | Test directly in v1; do not state as fact |
| D-16 | Twenty GPT-4o-mini games (1 May) are logged but not reported | E5 Blocks 15–16 | Low | Report as exploratory |
| D-17 | Temperature range stated as 0.0–1.0; Fig 6 includes 1.2 | E1 p.9, p.11 | Low | Note |
| D-18 | Attribution of the reduction: the Fig 12 caption credits CoT; the conclusion (p.19) and discussion (p.20) also credit the python-chess validation. Mechanically, substitution cannot lower how often a model *proposes* an illegal move; the legal-move list in the prompt can | E1 pp.17–20; E3 | Medium | Wording rule below |

**Wording rule (replaces the 30 Nov rule):** "In my thesis, prompt changes including chain-of-thought reduced illegal moves from 11–16% to 2–4% (as reported); the python-chess referee supplied the legal moves and replaced any illegal one, so none reached the board." The 3 Nov LinkedIn phrasing ("CoT plus a rule-checking referee cut illegal moves") is consistent with the thesis text and need not be corrected publicly.

---

## 7. Claims audit: public statements vs evidence

| Claim (where used) | Evidence | Verdict | Use from now on |
|---|---|---|---|
| Four LLMs made illegal moves 11–16% of the time; cut to 2–4% (CV, statements, LinkedIn) | E1 Fig 12 only (D-03) | Supported as *reported*; not reproducible | "In my thesis … (reported)"; be ready to explain how it was counted |
| A rule-checking referee checked every move; illegal ones were replaced (statements) | E3 | Supported | Keep |
| Many rounds of temperature changes did not move the illegal-move rate | Author account (D); thesis varies temperature | Plausible, not in raw data | Keep as personal account |
| About 80% of LLM-vs-LLM games were draws (LinkedIn) | E1 Fig 15: 53 of 60 | Understated, and includes move-limit draws | "53 of 60 LLM-vs-LLM games were drawn or hit the move limit" |
| Stockfish beat every model (LinkedIn) | E1 Fig 14 | Supported as reported; no records | Keep, cited to thesis |
| Llama 3.2 by Meta | E1; D-01 | Supported by the thesis; the notebook of 13 Apr used a derivative | Keep "Llama 3.2 (Meta)" (WA-1) |
| Draw rates 80–100% at both temperatures | E5 reproduces only with unfinished counted as draws | Needs qualification | "Most games were drawn or stopped unfinished" |

No claim was found to be contradicted by the evidence. Several are less precise than they read.

---

## 8. Historical research vs proposed research

| Layer | Period | What it is | Where it lives |
|---|---|---|---|
| **Historical** | Feb–May 2026 | The examined thesis and its surviving artefacts, unchanged | Thesis PDF (LIACS); `recovered/` with checksums |
| **Re-analysis** | Dec 2026 | Parsing and reconciling the surviving log; no new games | `analysis/`, `data/`, `results/`, this dossier |
| **Proposed, v1** | Dec 2026 | New, independent runs on a rebuilt harness, labelled as such | `src/` (to come), `results/v1/` |
| **Proposed, v1.1** | Dec 2026 | Extensions promised in the 3 Nov synthesis | `results/v1.1/` |

Rule: nothing in the proposed layers is ever presented as a thesis result, and thesis numbers are always cited to the thesis.

---

## 9. Next-step direction: "Fluent is not lawful", revised

The 3 Nov synthesis proposed three experiments: (1) fix the protocol (retry with feedback; score unfinished games), (2) give the model the board, (3) give it the legal-move list. D-02 shows that (2) and (3) were already supports in the recovered harness. The stronger, more honest question is therefore the reverse: **how much of the models' rule-following came from the scaffolding rather than the model?**

| Condition | Board (FEN) | Legal-move list | Reasoning | On illegal move | Tests |
|---|---|---|---|---|---|
| **H0 Thesis-like** | Yes | Yes | None, short answer | Random swap | Recovered harness, rebuilt |
| **A1 No list** | Yes | No | None | Random swap | Contribution of the list (exp 3, reversed) |
| **A2 History only** | No | No | None | Random swap | Contribution of the board (exp 2, reversed) |
| **A3 CoT** | Yes | No | Step-by-step, fixed answer line | Random swap | The CoT claim, with an adequate output budget |
| **A4 Retry** | Yes | No | CoT | One retry with the referee's reason | Exp 1a |
| v1.1 | as A3 | | | Unfinished games scored by Stockfish | Exp 1b and the draw hypothesis |

**Measurement fixes built in:** each reply is classed as *unreadable*, *readable but illegal*, or *legal* (D-03); unfinished games are reported apart from draws (D-05); the opponent is Stockfish at a low level, not the model itself (D-09); the exact model digest, prompts and seeds are logged (D-01, D-04); prompts describe the harness's real rules (D-14).

This supersedes the condition list in the 2 Dec repo plan (A–D), which assumed the thesis baseline used move history only.

**Opponent and cap:** every condition, H0 included, plays against Stockfish at a low level, so the conditions differ in one thing only. H0 is also run once in self-play with a 200 half-move cap (working assumption WA-3), as a check that the rebuilt harness behaves like the logged thesis runs.

---

## 10. Open provenance questions

| # | Question | Why it matters |
|---|---|---|
| Q1 | Which model tag produced the logged Llama 3.2 games: `llama3.2` or `GandalfBaum/llama3.2-claude3.7`? | D-01 |
| Q2 | Exact tags for Qwen 2.5, DeepSeek-R1 and Mistral 7B (sizes)? | Reproducibility |
| Q3 | Can you find the automated runner notebook (move cap, results table)? | D-05, D-06 |
| Q4 | How were the Fig 12 percentages counted, and over how many games? | D-03 |
| Q5 | Do you have the CoT prompt text anywhere (notebook versions, notes)? | D-04 |
| Q6 | Why was Mistral 7B @ 0.8 rerun? | D-08 |
| Q7 | Is Block 4's "TEMP 0.5" label or Figure 10's "0.8" correct? | D-07 |
| Q8 | Do you have Arena PGNs for the Stockfish and LLM-vs-LLM games? | D-13 |
| Q9 | What were the GPT-4o-mini runs for? | D-16 |
| Q10 | The LIACS public link, to confirm it matches the audited PDF | Provenance |

**Status (4 Dec 2026):** no further files exist, and Q1, Q3 and Q4 cannot be answered from memory. The questions stay open; the work proceeds on the working assumptions in section 11.

---

## 11. Working assumptions (adopted 4 Dec 2026)

**Rule: thesis first.** Where the surviving evidence is ambiguous, the thesis's own statement is the working assumption. Where a surviving file directly shows something different (for example, the 168 unfinished games in the log), that is recorded as a finding in sections 5–6, not as an assumption, because anyone with the public log can check it. Each assumption is revised if new evidence appears.

| ID | Open question | Working assumption | Basis | How the new work handles it |
|---|---|---|---|---|
| WA-1 | Q1: which Llama tag produced Blocks 1–5 | **Meta's Llama 3.2, as the thesis states** | The thesis names Meta's Llama 3.2. The 13 Apr notebook used a community derivative, but no record shows which tag the automated runs of 19–23 Apr used, so the thesis statement stands (D-01 stays disclosed) | Historical results are labelled "Llama 3.2 (Meta), per the thesis". New runs use the official `llama3.2:3b` tag with its digest logged |
| WA-2 | Q4: how Figure 12 was counted | **Counted per game, as the thesis states** ("counting the number of illegal moves" in each test run), most plausibly by tallying the referee's fallback messages | The recovered code prints one message per rejected reply; the thesis describes per-run counting | Figure 12 is cited as reported. The new harness stores every reply and splits *unreadable*, *readable but illegal* and *legal*, so future figures can be recounted by anyone |
| WA-3 | Q3: what the automated runner did | **Self-play, same harness as the notebook, games stopped at 200 half-moves, result taken from python-chess** (`*` when stopped) | Thesis: "max moves 200"; Figure 13 averages cap at exactly 100 full moves (= 200 half-moves); the log uses python-chess's `*` | H0 rebuilds this runner as specified and is labelled a reconstruction, not the original |
| WA-4 | Q2: tags of the other models | Ollama's default tags at the time; sizes unrecorded | No other evidence | Historical results carry no size claims; new runs record exact tags |
| WA-5 | Q5: CoT prompt | Lost | No copy exists | A3 uses a new, published CoT prompt, labelled new |
| WA-6 | Q6: Mistral 0.8 rerun | Reason unknown | — | Both blocks are reported side by side |
| WA-7 | Q7: Block 4 label (0.5) vs Figure 10 (0.8) | **Figure 10 is taken as correct**: Block 4 was a 0.8 run with a mislabelled header, and Block 5 was a second, shorter 0.8 run | The thesis is the examined record; one of the two labels is wrong and nothing shows which; a second run at the same setting also occurred for Mistral (Blocks 12, 14) | The label conflict stays listed as D-07 |
| WA-8 | Q8: Stockfish and LLM-vs-LLM records | None exist | — | Figures 14–15 cited as thesis-reported only |
| WA-9 | Q9: GPT-4o-mini runs | Exploratory, outside the thesis scope | Not mentioned in the thesis | Reported as exploratory in the re-analysis |
| WA-10 | Q10: LIACS public copy | Same as the audited PDF of 19 May 2026 | Same title, author, supervisors and date | Link added to the README once confirmed |

**Consequence for the public claims:** no working assumption contradicts a thesis claim. The wording rules in sections 6 and 7 still apply, because they rest on findings in the surviving files, not on assumptions.

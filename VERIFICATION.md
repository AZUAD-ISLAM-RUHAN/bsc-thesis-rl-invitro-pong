# Verification log

These checks were run on 11 November 2026, before this repository was published. Each line says what was checked, how, and what came out.

## Code
| Check | Result |
|---|---|
| `noise_lib.py` in `archive/Thesis_Step10_Noise_Search.ipynb` (Cell 3) vs `code/noise_lib.py` | Identical, except one option added on 13 Nov: `hide_paddle` (proposal RQ3), off by default. After the change, 8 saved games (DynaQ clean and relative, DynaQ eye80 and hand80, DynaQ-replay eye75) were re-run: 8 of 8 identical |
| `search_lib.py` in the same notebook (Cell 4) vs `code/search_lib.py` | Identical |
| `noise_lib.py` in `archive/Thesis_Step8_Noise_Experiment.ipynb` vs `code/noise_lib.py` | Identical (apart from the `hide_paddle` option above) |
| `thesis_stats.py` in `archive/Thesis_Step9_Statistics.ipynb` vs `code/thesis_stats.py` | Identical |
| Noise wrapper at 0% noise vs the authors' agent alone (seeds 0–2) | Identical scores |
| Authors' engine version | `aswinpaul/adaptive-behaviour` HEAD was `dba7c2b` (23 Oct 2026) for the whole period of our runs; the notebooks pin it |

## Results files
| Check | Result |
|---|---|
| Every "mean" line printed in `archive/Thesis_Step10_Noise_Search.ipynb` (75 lines, Cells 5–10) vs the mean of the same condition in `results/*.csv` | 75 of 75 match (to 3 decimals) |
| Row counts printed by the notebook ("5200 / 2900 already saved") vs `results/*.csv` | Match: Heuristic 5,200; DynaQ 2,900; DynaQ-replay 2,504 saved + 96 run in the last cell = 2,600 |
| Seeds per condition | Exactly 100 (seeds 0–99) for all 107 conditions; no duplicates |
| Measured noise rate vs requested rate | Matches at every level: the largest gap across all 107 conditions is 0.13 percentage points |
| Results kept from the week-2 files (3,200 rows) | Present unchanged in the final files |

## Reproduction
| Check | Result |
|---|---|
| Your Step 1 cells (DynaQ 100 seeds, DynaQ-replay 10 seeds) re-run exactly as written, all seeds in one process | 109 of 110 printed seeds identical; averages DynaQ early 0.942 / later 1.267 (notebook 0.943 / 1.267), DynaQ-replay 0.868 / 1.069 (identical). The one difference, DynaQ seed 0, is expected: in Colab other cells ran in the same process before it (`results/checks/step1_single_process_rerun.csv`) |
| Same seeds, one process per seed (the final method) vs one process for all seeds | 0 of 100 DynaQ seeds exactly identical (closest pair 0.0004 apart; 1 of 100 identical when rounded to 2 decimals, as the notebooks print): a seed's result depends on what ran before it in the same process. This is why Step 1's 1.27 differs from the published 1.17, and why all final results use one process per seed |
| Every per-seed value printed in `archive/Thesis_Step10_Noise_Search.ipynb` progress lines (206 values) vs `results/*.csv` | 206 of 206 match |
| `results/*.csv` vs the CSV files downloaded from the project's Google Drive | Byte-for-byte identical (SHA-256) |
| Clean scores vs Paul et al. Table S5 | DynaQ 1.165 (paper 1.17), DynaQ-replay 1.042 (1.04), fixed rule 12.070 (12.07) |
| Culture data vs Paul et al. Table 3 (chip 7282 excluded) | MCC 7 chips / 110 sessions / 7,317 rallies; HCC 12 / 138 / 9,528: identical |
| 15 DynaQ / DynaQ-replay seeds at 55–80% noise, re-run on a second machine | 15 of 15 identical (`results/checks/dynaq_rerun_second_machine.csv`) |
| `reproduce/R1` quick check (3 DynaQ seeds) | Identical to `results/DynaQ.csv` |
| Random agent, 100 seeds, re-run locally | 0.771 [0.736, 0.807]; paper 0.80 [0.77, 0.83] (overlapping) |
| Fixed rule re-run locally (not seeded in the engine) | clean 12.147 vs 12.070; eye77 0.847 vs 0.845; hand95 0.838 vs 0.850. All differences fall inside the 95% interval of the difference; every conclusion is unchanged (`results/checks/fixed_rule_rerun_summary.csv`) |
| `analysis/A1` statistics vs `stats/week2_*.csv` and `stats/week3_*.csv` | Identical (seeded bootstrap) |
| Agent-vs-culture outcomes | Week 2: 63 different, 1 inconclusive. Week 3: 158 different, 37 inconclusive, 19 equivalent; 0 with the agent significantly worse |
| `reproduce/MAIN_controlled_run_colab.ipynb`, tested locally with Drive paths replaced | Quick check identical; hidden-paddle, eye80 and eye77 test runs work; comparison cell reports 2/2 identical DynaQ games |
| `reproduce/MAIN_controlled_run_colab.ipynb`, every cell run end to end on 13 Nov (Drive paths replaced by local folders; 2 seeds per condition instead of 100) | 49 cells, 0 errors, 14 minutes. All 133 condition lists (Parts A, B, C, D, R) ran. DynaQ 58/58 and DynaQ-replay 52/52 games identical to `results/`; fixed rule 0/104 identical, as expected because it is not seeded. Measured noise rates match the new 1% levels. The 24 Part R levels fill exactly the windows where each mean first fell below 0.88, and none of them was already in `results/` |

## Step 11 (1% refinement, checked 15 Nov 2026)
| Check | Result |
|---|---|
| Rows from before Step 11 in the new `results/*.csv` | All present and unchanged |
| New levels | Fixed rule eye73–74, hand91–93; DynaQ eye76, hand76–79; DynaQ-replay eye71–74, hand66–69; exactly 100 seeds each |
| Measured noise rate vs requested | Matches at every new level |
| New DynaQ and DynaQ-replay games re-run locally | DynaQ 200/200, DynaQ-replay 100/100 identical |
| Level-by-level test vs human cells (`stats/rq2_levelwise_vs_HCC.csv`) vs `stats/week3_agent_vs_culture.csv` | 102 shared levels: identical means; 101/102 same outcome. The one difference (DynaQ-replay hand50, adjusted p 0.047 vs 0.062) is at the 0.05 border and comes from the larger correction family |

## Step 12 (hidden paddle, checked 15 Nov 2026)
| Check | Result |
|---|---|
| Whole notebook run locally with 100 seeds per agent before release | 17 cells, 0 errors |
| Colab output (user's run) vs local run | 20/20 printed seed values, both means and all intervals and p-values (no-culture branch) identical |
| What the agent actually receives (3 seeds instrumented) | Paddle value always 0; real paddle moved over 6 rows; scores identical to the notebook |
| Earlier rows after appending `hidden` | Unchanged; 100 new rows per agent, seeds 0–99 |
| Ball-only control (30 seeds per rule, global NumPy seeded) | Re-run gave identical values (`results/checks/ball_only_control.csv`) |

## Final checks for the submitted thesis (15 Nov 2026)
| Check | Result |
|---|---|
| Fresh copy of the engine cloned from GitHub at `dba7c2b` | Source identical to the copy used for all runs; `dba7c2b` was still the latest commit |
| `analysis/build_all.py` rebuilds all statistics | Identical to `stats/week2_agent_vs_culture.csv`, `week2_noise_vs_clean.csv`, `rq2_levelwise_vs_HCC.csv`, `rq2_crossing_points.csv`, `rq3_hidden_paddle_stats.csv` (the script stops if not) |
| `analysis/check_thesis_numbers.py` on the thesis LaTeX source | 0 unaccounted numbers; 31 of 31 targeted claims match |
| DynaQ / DynaQ-replay replayed (sets A and B, 23 conditions incl. hidden paddle) | 104 of 104 games identical to `results/` |
| Fixed rule, clean, unseeded replays (set B; 11 Nov) | 12.473 and 12.147 vs saved 12.070; differences inside the 95% CI; 0 seeds identical (expected: unseeded) |
| Random player, clean, unseeded replays (sets A and B) | 0.801 and 0.775 vs saved 0.771; differences inside the 95% CI |
| Fixed rule and random player with NumPy's global generator seeded | Exactly reproducible: run 1 = run 2 for every seed (fixed rule clean 30, eye77 100; random 100), and set B reproduced set A seed for seed |
| Seeded fixed rule at eye77 | 0.890 vs 0.845 in the main run (same seeds), 95% CI of difference [-0.02, 0.11]: the fixed rule's mean breaking points depend on the serve |
| Statistical breaking points with bootstrap seeds 1, 2, 3 | Same six levels each time |
| Process check, exact comparison | 0 of 100 DynaQ seeds exactly identical between one-process and one-process-per-seed runs (closest pair 0.0004 apart) |
| Culture rally counts | 7,317 (MCC) and 9,528 (HCC) are totals over both windows; later window 5,256 and 6,887 |

## Known limits
- `archive/Thesis_Step8_Noise_Experiment.ipynb` is the executed notebook from Google Drive (added 30 Nov 2026), with outputs; its results table matches `results/`. `archive/Thesis_Step9_Statistics.ipynb` is the code as written; its executed copy was not kept. It was re-run on 30 Nov 2026 on the Drive data (`archive/Thesis_Step9_Statistics_rerun_executed_2026-11-30.ipynb`) and all 93 rows match `stats/week2_*.csv`.
- The Step 1 baselines (DynaQ 1.27) were run with all seeds in one process and are superseded (see README).

## Review of 23 Nov 2026: changes made (26 Nov 2026)
- All 20 points of the 23 Nov review were checked against the code, data and sources and found valid.
- New control `analysis/rq3/ball_only_control_v2.py` (results/checks/ball_only_control_v2.csv): always-0/1/2, Rule A, Rule B, 100 seeds each, a fresh process per game, seeded.
  Never pushing (always 2) scores 1.854 [1.67, 2.05]; Rule B 1.514 [1.35, 1.69]; Rule A = always 1 on every seed (0.780).
- The old `ball_only_control.py` used `pool.map` (chunksize > 1), so several games shared one process; it is superseded. All main runs use `imap_unordered` (chunksize 1) and are unaffected.
- `search_lib.search()` (stop after two levels below MCC) was not used by Steps 10–11; they stopped at the first level below 0.88. Documented.
- Rebuilt with build_all.py: all saved stats still match; check_thesis_numbers.py reports 0 unaccounted numbers and 32/32 claims passing.

## Strict review and hallucination audit: changes made (30 Nov 2026)
- Title changed to "Degrading Artificial Players to the Level of Living Neurons: Observation Noise, Action Noise and Missing Information in DishBrain Pong".
- Noisy-input premise removed. The thesis now quotes Paul et al. v2 ("the observations are assumed to be fully observable states, as there is no noise in communicating the states to the chip") and states that the reliability of the cultures' channels was not measured; noise is used only as a yardstick for the artificial players.
- "Always clean game" now names the one exception (Paul et al. Table S11, two active-inference agents).
- Row-occupancy statement in Section 2.2 now rests on `analysis/checks/log_row_occupancy.py` -> `results/checks/row_occupancy.csv` (10 clean games, 5 fixed rule + 5 DynaQ, fresh process each): ball row 7 = 0.2-0.4% of observations; paddle rows 0 and 7 never; paddle row 6 only in DynaQ games (0.13%); DynaQ paddle in row 5 for 95% of observations. The earlier "0.5% in one game" figure had no saved log and was replaced.
- Equivalence-margin sensitivity: `analysis/checks/margin_sensitivity.py` -> `stats/margin_sensitivity.csv`. Better/equivalent/inconclusive/worse = 63/0/57/0 (+-0.05), 63/22/35/0 (+-0.10, used), 63/49/8/0 (+-0.15). The +-0.10 margin is not in the proposal; the thesis says so.
- Dyna-Q code facts added to Chapter 4, checked in `agents/agent_dynaq.py`: Q-table starts at 0; `np.argmax` returns action 0 on ties; the target always bootstraps (no terminal handling after a miss); reward +1 hit, -1 miss, 0 otherwise (`revision_runners.DynaQPolicy`).
- Ball-only control rerun: 50 of 50 replayed games identical (`results/checks/rerun_ball_only_v2.csv`).
- Uncited or speculative sentences removed or reworded (Ch. 1 "drew wide attention", Ch. 3 "all of these studies share the view", Ch. 6 "averages over many visits", "encoding could matter more than decoding", "biological noise is likely correlated", "main reason why inconclusive").
- Ethics and Data/Code availability statements added. Dual-scale action-noise table (Table 5.4) and margin table (Table 6.1) added.
- Rebuilt: 0 LaTeX errors; check_thesis_numbers.py: 0 unaccounted numbers, 32/32 claims.
- Ball-only control FULL rerun by the authors in Colab (30 Nov 2026): identical 500/500; means always0 0.819, always1 0.780, always2 1.854, ruleA 0.780, ruleB 1.514.

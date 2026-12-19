# Degrading Artificial Players to the Level of Living Neurons: Observation Noise, Action Noise and Missing Information in DishBrain Pong

BSc thesis, Department of Computer Science and Engineering, Metropolitan University, Sylhet  
**Authors:** Azuad Islam Ruhan, Limon Roy Apu  
**Supervisor:** Md. Mushtaq Shahriyar Rafee

In 2022, Kagan et al. showed that cultured cortical neurons (DishBrain) can learn to play a simplified Pong. Paul et al. later compared artificial agents with those cultures using the same game engine. This project asks how much noise it takes before an artificial agent plays no better than the neurons.

We take three agents from the authors' open-source engine: a fixed rule that moves toward the ball, tabular Dyna-Q, and Dyna-Q with 10 replay steps. We add two kinds of noise to each:

- **Observation (eye) noise:** with probability ε, the agent is shown a random game state and learns from what it was shown.
- **Action (hand) noise:** with probability η, a random move (one of all three) is executed. The agent still learns from the move it chose (as in Paul et al., Sec. 4.9). Because the random move equals the chosen one a third of the time, the executed move actually changes at a rate of 2η/3.

We then raise both until each agent's score drops to the cultures' level.

## Main results

| Agent | Clean score | Eye noise: no longer significantly above human cells | Eye: first mean below 0.88 (1% steps) | Hand noise: no longer significantly above | Hand: first mean below 0.88 (1% steps) |
|---|---|---|---|---|---|
| Fixed rule | 12.07 | 55% | 74% | 90% | 93% |
| DynaQ | 1.17 | 40% | 76% | 65% | 80% |
| DynaQ-replay | 1.04 | 50% | 75% | 50% | 70% |

"No longer significantly above" = first *tested* noise level (the grid has gaps, so the true point lies between the previous tested level and this one; see Table 5.3 of the thesis) at which the bootstrap 95% interval of (agent − human cells) includes zero after Benjamini–Hochberg correction over all 120 noise levels (`analysis/build_all.py`, `stats/rq2_levelwise_vs_HCC.csv`, `build/figures/rq2_breaking_zones.png`). Near 0.88 the curves are flat and the level means move by about ±0.03 between neighbouring levels, so the "first mean below 0.88" column is fragile; we report it for continuity with the weekly reports. Straight-line fits around the crossing (also in `analysis/build_all.py`; `stats/rq2_crossing_points.csv`) give wide intervals for the same reason.

- Human cultures (HCC) score 0.88 [0.82, 0.95] and mouse cultures (MCC) 0.85 [0.81, 0.91]; a random agent scores about 0.80.
- Across all 120 noise levels, no agent was ever significantly worse than human cultures (63 levels significantly better, 22 equivalent, 35 inconclusive).
- Light noise breaks the fixed rule at once (−71% at 5% eye noise). The learning agents change much less: DynaQ-replay not significantly at any planned level; DynaQ only at eye 25% (−12%), eye 40% (−18%) and hand 20% (−9%).
- Hand-noise levels are nominal. On the effective scale (2η/3) the hand breaking points are lower, so we make no general claim that one noise type is worse.
- Score is mean rally length (hits per rally) in the later part of a 70-rally session, as in Paul et al.
- Each level uses 100 seeds; 12,800 games in total (including 200 hidden-paddle games and 100 random-agent games).
- **Hidden paddle (RQ3):** DynaQ 1.165 → 1.094 (−6%, not significant; still above both cultures); DynaQ-replay 1.042 → 0.817 (−22%; equivalent to MCC, not distinguishable from HCC). Control (`analysis/rq3/ball_only_control_v2.py`, 100 seeds each, fresh process per game, seeded): a player that **never pushes the paddle scores 1.854 [1.67, 2.05]**, above both cultures and both learning agents; Rule B (ball row only) 1.514; Rule A and always-action-1 0.780 (identical on every seed). So scoring above the cultures in this game is not by itself evidence of skill. Stats: `stats/rq3_hidden_paddle_stats.csv`.

Full tables: `analysis/A1_results_and_statistics.ipynb` (already executed) and `stats/`.

## Repository layout

| Folder | What it holds |
|---|---|
| `code/` | `noise_lib.py` (noise wrapper and runner; `hide_paddle` added for RQ3, off by default), `search_lib.py` (step-wise search; not the rule used in Steps 10–11, see its docstring), `thesis_stats.py` (statistics), `levels.py` (fixed list of every reported condition) |
| `analysis/` | **Start here.** `build_all.py` rebuilds every thesis table, figure and number; `check_thesis_numbers.py` checks the thesis text against them; `reruns/` replays games |
| `reproduce/` | Clean notebooks that re-run the experiments from scratch, on a fixed list of levels |
| `archive/` | The notebooks exactly as we ran them, with their original outputs (provenance) |
| `results/` | Raw results: one row per game (player, condition, seed, early and later score, measured noise rate) |
| `stats/` | Statistics tables for week 2 (11 conditions) and week 3 (all 107 conditions) |
| `reports/` | Proposal, weekly reports and figures |
| `docs/` | Limitations and future work found in the source papers, with feasibility notes |
| `report/` | Final thesis report (PDF), one-page summary and task sheet (21 December 2026) |

## How to reproduce the thesis

All commands are run from the repository root. Times are for an ordinary laptop with 2 cores.

**Step 0. Set up (about 5 minutes).**
```bash
git clone https://github.com/AZUAD-ISLAM-RUHAN/bsc-thesis-rl-invitro-pong
cd bsc-thesis-rl-invitro-pong
pip install -r requirements.txt                    # exact versions we used
git clone https://github.com/aswinpaul/adaptive-behaviour ../adaptive-behaviour
git -C ../adaptive-behaviour checkout dba7c2b1e0e20a92d05187f4771aeef9e5084e3f
export ADAPTIVE_REPO=$(cd ../adaptive-behaviour && pwd)
```
Download `in_vitro_cells_sentience.csv` from the OSF project of Khajehnejad et al. (https://osf.io/cnpzf/) and put it at `data/in_vitro_cells_sentience.csv`. We do not redistribute it.

**Step 1. Rebuild every table, figure and number in the thesis (about 1 minute).**
```bash
python analysis/build_all.py
```
This reads `results/` and the culture data and writes `build/figures/*.png`, `build/tables/*.tex` (the rows of every generated thesis table) and `build/numbers.json` (every number quoted in the text). It also recomputes the statistics and stops with an error if they differ from the saved tables in `stats/`. All resampling uses fixed seeds, so the output is the same on every run.

**Step 2. Check the thesis text against the code (seconds).**
```bash
python analysis/check_thesis_numbers.py PATH/TO/THESIS_LATEX_FOLDER
```
Every decimal number and percentage in the LaTeX source must match `build/numbers.json`, a generated table, or an outside source listed in the script (for example Paul et al. Table S5). The script prints anything it cannot account for. For the submitted thesis it reports 0.

**Step 3. Replay games (hours).**
- `analysis/checks/log_row_occupancy.py` (10 clean games; `results/checks/row_occupancy.csv`) supports the row-occupancy statement in Section 2.2, and `analysis/checks/margin_sensitivity.py` (`stats/margin_sensitivity.csv`) gives Table 6.1 (equivalence margins 0.05/0.10/0.15).
- `analysis/reruns/rerun_checks_setA.py` and `rerun_checks_setB.py` replay the samples reported in Appendix B (learning players from every stage; fixed rule and random player unseeded and seeded). Outputs: `results/checks/rerun_setA_*.csv`, `results/checks/rerun_setB.csv`.
- `reproduce/MAIN_controlled_run_colab.ipynb` reruns every condition on Google Colab. Its Part R runs 24 levels at 1% steps, a superset of the 18 levels we actually ran in Step 11 (listed in `code/levels.py`).
- `reproduce/R1_week2_noise.ipynb`, `R2_week3_thresholds.ipynb`, `R3_random_floor.ipynb`: the same games in three notebooks (about 15 h, 27 h and 20 min on free Colab; they resume where they stop).

**What will and will not match exactly.**
- DynaQ and DynaQ-replay: every game replays to the last decimal, because the player's seed also seeds NumPy's global generator, which the game uses to serve the ball.
- Fixed rule and random player: the authors' code does not seed that generator for them, so each rerun serves the ball differently and gives slightly different scores. The differences we measured are in Appendix B of the thesis and in `VERIFICATION.md`; none changes a conclusion. Seeding the generator yourself (as `rerun_checks_setA.py` does with `seeded=True`) makes them exactly reproducible, but then the games are no longer the authors' setup.

## How the experiment actually ran (provenance)

The `reproduce/` notebooks run a fixed list of levels. We originally found those levels step by step, and the history matters for reading `archive/`:

1. **Step 1** (`archive/Thesis_Step1_Pong_Setup.ipynb`): first baselines, run with all seeds inside one Python process. That gave DynaQ 1.27, higher than the published 1.17. Running one fresh process per seed, as the authors' `run_baseline.py` does, reproduced Table S5 exactly. **All reported results use one process per seed;** the Step 1 numbers are superseded.
   - **Step 6** (`archive/Thesis_Step6_Data_Check.ipynb`): a first look at the OSF culture data.
2. **Step 7** (`archive/Thesis_Step7_Noise.ipynb`): a 3-seed trial of the noise wrapper.
3. **Step 8** (`archive/Thesis_Step8_Noise_Experiment.ipynb`): the 11 week-2 conditions, 100 seeds each. This is the executed notebook from our Google Drive, with outputs: zero noise gives results identical to the authors' player, measured noise rates match the requested ones, and the results table matches `results/` and Paul et al. Table S5. The DynaQ-replay run was stopped once and resumed (906 of 1100 runs were already saved; the notebook skips finished seeds). `Thesis_Step8_Noise_Experiment_as_written.ipynb` is the same code without outputs. `code/noise_lib.py` is this notebook's noise code plus the `hide_paddle` option added for RQ3 (off by default, so it does not change these runs).
4. **Step 9** (`archive/Thesis_Step9_Statistics.ipynb`): statistics for week 2. The copy here is the code as written; the executed copy of this notebook was not kept. Its results are fully reproduced by `analysis/A1`, Section 4, and `analysis/build_all.py` checks them against `stats/week2_*.csv`. On 30 Nov 2026 it was re-run in Colab on the Step 8 results in our Google Drive (`archive/Thesis_Step9_Statistics_rerun_executed_2026-11-30.ipynb`): culture file md5 f9ac231e…, all 64 + 29 rows match `stats/week2_*.csv` ("ALL MATCH").
5. **Step 10** (`archive/Thesis_Step10_Noise_Search.ipynb`):
   - **Cell 5** first ran `sl.search(...)`, raising the fixed rule's eye noise **1% at a time from 41% to 66%**. It was stopped while 67% was running.
   - We then switched to **5% jumps** with the `jump()` function shown in the notebook. It continued at 67%, finishing the seeds that were still missing, then ran 72% and 77%.
   - **Cells 6–10** were changed to `jump(...)` before they were run.
   - The saved notebook therefore shows the final code, while its Cell 5 output still records the earlier 1% search. Both stages used the same `noise_lib.py` and saved to the same files.

6. **Step 11** (`archive/Thesis_Step11_RQ2_Breaking_Points.ipynb`): the same `jump()` in 1% steps inside each 5% window where the mean first fell below 0.88 (fixed rule eye 73–74, hand 91–93; DynaQ eye 76, hand 76–79; DynaQ-replay eye 71–74, hand 66–69). 18 new levels, 1,800 games, saved to the same files.

7. **Step 12** (`archive/Thesis_Step12_RQ3_Hidden_Paddle.ipynb`): hidden paddle for DynaQ and DynaQ-replay, 100 seeds each, saved as condition `hidden`.

## Reproducibility

- **DynaQ and DynaQ-replay are exactly reproducible.** Their seed controls the whole game. 15 high-noise seeds re-run on a second machine matched to the last decimal, and `R1`'s quick check compares three seeds automatically.
- **The fixed rule and the random agent are not exactly reproducible.** In the authors' engine, the ball's serve uses NumPy's global random state, which only the Dyna-Q agents seed. A re-run therefore gives a slightly different mean. See `VERIFICATION.md` for how large the difference was when we re-ran it.
- The statistics are seeded (`seed=0`), so `analysis/A1` reproduces `stats/` exactly.

## Note on action labels in the engine

In `revision_runners.py` the actions are named STAY=0, UP=1, DOWN=2, but `pongGymEnv.step` adds +10 to the paddle velocity for action 0, −10 for action 1 and nothing for action 2 (the paddle keeps momentum with friction). This does not change any result here; it matters only when writing new hand-coded rules.

## Differences from Paul et al.

Our observation noise replaces what the agent sees. Paul et al.'s observation noise mixes the agent's likelihood matrix toward uniform (Aε = (1−ε)A + ε/n) while the game keeps showing the true state; the Dyna-Q agents and the fixed rule have no such matrix. Action noise is the same in both. Results are compared with theirs in direction, not number for number.

## Sources

- Kagan B. J. et al. (2022). In vitro neurons learn and exhibit sentience when embodied in a simulated game-world. *Neuron* 110:3952–3969.
- Paul A., Khajehnejad M., Habibollahi F., Kagan B. J., Razi A. A memory-based active inference model of DishBrain-like adaptive behaviour. arXiv:2508.06980. Code: https://github.com/aswinpaul/adaptive-behaviour
- Khajehnejad M. et al. (2025). Dynamic network plasticity and sample efficiency in biological neural cultures: a comparative study with deep reinforcement learning. *Cyborg and Bionic Systems* 6:0336 (arXiv:2405.16946).

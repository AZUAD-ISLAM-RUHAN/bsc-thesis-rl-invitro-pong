# Open limitations and future work in the DishBrain papers, and what we can add (verified 11 Nov 2026)

## Sources checked
- Paul et al., "A Memory-Based Active Inference Model of DishBrain-like Adaptive Behaviour", arXiv 2508.06980v2 (full text, local PDF).
- Kagan et al. 2022, Neuron (bioRxiv full text, 2021.12.02.471005).
- Khajehnejad et al., arXiv 2405.16946, published as "Dynamic Network Plasticity and Sample Efficiency in Biological Neural Cultures: A Comparative Study with Deep Reinforcement Learning", Cyborg and Bionic Systems 6:0336 (2025) (PMC12320521).
- Novelty check: an SBI survey (arXiv 2604.27933, 2026) plus web searches. No study was found that injects observation or action noise into agents and compares them against DishBrain cultures, apart from Paul et al. Table S11.

## Gaps, with verbatim quotes and feasibility for us

| # | Gap (source quote) | Already done by someone? | Feasible for us? | Value for a paper |
|---|---|---|---|---|
| 1 | Paul: "Pong under full observability is solved better by a reactive controller than by any agent we simulate … this task does not discriminate between the schemes … A demonstration of feasibility would require an environment in which the structure the planning schemes represent struggle." | No | Partly done: our noise study already shows the fixed rule's advantage shrinking from about 10× to parity (55–65% eye noise), though it never reverses. A delay or occlusion condition could test the claim directly. | High |
| 2 | Paul Table S11: noise tested only on CFL-4 and DP-5, at 3 levels; "The DP-5 rows rest on six seeds and are indicative only." The baselines (DynaQ, heuristic) were never tested under noise, and the agents were never compared with the cultures under noise. | No (we are doing it) | Done or in progress: 3 agents, levels up to 95%, 100 seeds, culture comparison | High (core contribution) |
| 3 | Khajehnejad: no noise or perturbation added to DQN/A2C/PPO. Future studies should explore "more diverse task environments, adaptive feedback mechanisms, and richer sensory inputs". | No | Yes. We ran the authors' DQN (ball-position input, same engine via readState.py) locally at about 27 s per seed. A2C and PPO are not timed yet. | Very high |
| 4 | Khajehnejad: the cultures "received only a fraction of the input information density compared to their RL opponents". | Partly (their ball-position input) | Yes. Our relative view is a first step; an 8-segment, ball-only input for DynaQ is cheap. | Medium |
| 5 | Khajehnejad: "the space of hyper-parameters is too large"; deep RL is sensitive to hyper-parameters. | No (for tabular agents under noise) | Yes and cheap: a small grid over DynaQ learning rate, discount and exploration at 2–3 noise levels | Medium |
| 6 | Paul: "Future research should therefore focus on disentangling the respective roles of memory, planning, and fast adaptive dynamics in both synthetic and biological agents." | No (for noise) | Yes and cheap: sweep DynaQ replay/planning steps (0, 1, 5, 10, 20, 50) under noise | High |
| 7 | Paul: the noise runner exists (trial_noise_CFL4.py) but was used at only 3 levels. | No | Yes. We ran CFL-4 locally at about 42 s per seed (one seed, clean). | High (but needs Sir's OK: it is outside "tabular RL") |
| 8 | Kagan 2022: "between session learning over multiple days was not observed so robustly"; "Cultures appeared to relearn associations, with each new session." Khajehnejad: "long-term learning dynamics in BNNs remain an open question". | No (agent side) | Yes. The OSF data has session_num/date per chip, and agents can carry their table across sessions. | Medium–High |
| 9 | Kagan 2022 control conditions: the OSF data includes groups 1, 3 and 4 with mean later-window rally length 0.78, 0.69 and 0.75. Group 4 is in-silico (tag 'in-silico_ratecode_spikes_reseed'). Groups 1 and 3 look like media-only and rest controls, but this needs confirmation from the paper's labels. | Used in Kagan 2022 | Yes, with zero compute: empirical floors from real data alongside the random agent (0.77 ours, 0.80 paper) | Medium |
| 10 | Kagan 2022: "information alone is not sufficient; feedback is required"; Khajehnejad: "adaptive feedback mechanisms". The idea is to train agents with DishBrain-style feedback (no reward; unpredictable input after a miss). | No | Possible, but it needs a new learning rule. Risky before December. | High but risky |
| 11 | Kagan 2022: "sensory stimulation is magnitudes coarser"; "Future work … other neuronal cell types"; hardware and wetware engineering. Khajehnejad: "opaque chips"; long-term culture stability. Paul: whether model variables "correspond to measurable neural quantities". | — | Not feasible: needs wet-lab work or raw spike data | — |

## Run-time evidence (measured)
- DynaQ about 19 s per seed, DynaQ-replay about 40 s, fixed rule about 23 s (median, from our Colab CSVs).
- Authors' DQN (ball-position input): 2 seeds in 55 s on one CPU core (local test, 11 Nov). It needed two small compatibility fixes for new library versions: readState.py from the adaptive-behaviour repo, and Image.CUBIC → Image.BICUBIC.
- Authors' CFL-4 noise runner: 1 seed in 42 s (local test, 11 Nov).

## Suggested package for a journal paper
1. Core (have): noise dose-response and crossing points for 3 agents vs cultures, with bootstrap/BH/equivalence statistics.
2. Add deep RL (DQN, A2C, PPO) under the same noise (gap 3).
3. Add a memory/planning sweep (replay steps) under noise (gap 6).
4. Add empirical floors from the OSF control groups (gap 9), once the labels are confirmed.
5. Optional, with Sir's approval: CFL-4 at extended noise levels (gaps 2 and 7), and a delay/occlusion condition (gap 1).

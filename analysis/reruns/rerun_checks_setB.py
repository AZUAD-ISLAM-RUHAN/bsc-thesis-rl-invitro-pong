"""Rerun set B for the thesis (Appendix B). Output: results/checks/rerun_setB.csv

Usage:  ADAPTIVE_REPO=/path/to/adaptive-behaviour python rerun_checks_setB.py OUT_DIR

Runs, each game in a fresh process (as in all thesis results):
  1. learning_sample : DynaQ and DynaQ-replay, 3 seeds x 9 conditions from every stage,
                       compared value-for-value with results/*.csv
  2. unseeded_rerun  : fixed rule and random player, clean, seeds 0-99, run exactly as the
                       authors' code runs them (NumPy's global generator NOT seeded)
  3. seeded_A/B      : fixed rule and random player, clean, seeds 0-29, with NumPy's global
                       generator seeded with the seed before the game; run twice (A and B)
"""
import os, sys, csv, time, multiprocessing as mp
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "code"))

def game(args):
    tag, player, cond_name, seed, seed_global = args
    import noise_lib as nl, levels
    rr = nl._setup_engine()
    if seed_global:
        np.random.seed(seed)
    base = rr.BASELINES[player](seed)
    p = nl.make_noisy_player(rr, base, seed, **levels.noise_of(cond_name))
    d = rr.run_seed(p, seed=seed)
    w = d.groupby("half").hit_count.mean()
    return dict(tag=tag, player=player, condition=cond_name, seed=seed,
                early=float(w.get(0.0, np.nan)), later=float(w.get(1.0, np.nan)))

def main(out):
    os.makedirs(out, exist_ok=True)
    jobs = []
    sample = {"DynaQ": ["clean", "eye05", "hand20", "relative", "eye60", "hand60", "eye76", "hand78", "hidden"],
              "DynaQ-replay": ["clean", "eye05", "hand20", "relative", "eye60", "hand60", "eye72", "hand67", "hidden"]}
    for pl, conds in sample.items():
        for c in conds:
            for s in (0, 37, 99):
                jobs.append(("learning_sample", pl, c, s, False))
    for pl in ("Heuristic", "Random"):
        for s in range(100):
            jobs.append(("unseeded_rerun", pl, "clean", s, False))
        for rep in ("A", "B"):
            for s in range(30):
                jobs.append((f"seeded_{rep}", pl, "clean", s, True))
    f = os.path.join(out, "rerun_checks.csv")
    done = set()
    if os.path.exists(f):
        with open(f) as fh:
            done = {(r["tag"], r["player"], r["condition"], int(r["seed"])) for r in csv.DictReader(fh)}
    jobs = [j for j in jobs if j[:4] not in done]
    fields = ["tag", "player", "condition", "seed", "early", "later"]
    if not os.path.exists(f):
        with open(f, "w", newline="") as fh: csv.DictWriter(fh, fields).writeheader()
    print(len(jobs), "games to run", flush=True)
    with mp.get_context("spawn").Pool(2, maxtasksperchild=1) as pool:
        for i, row in enumerate(pool.imap_unordered(game, jobs), 1):
            with open(f, "a", newline="") as fh: csv.DictWriter(fh, fields).writerow(row)
            if i % 25 == 0: print(i, "done", flush=True)

if __name__ == "__main__":
    main(sys.argv[1])

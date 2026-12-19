# Rerun set A (15 Nov 2026, 05:42-06:15). Outputs: results/checks/rerun_setA_*.csv  Usage: python rerun_checks_setA.py ENGINE_DIR OUT_DIR {dynaq|seeded|unseeded}
"""Reproducibility checks run for the final thesis.

1. Replays a sample of DynaQ / DynaQ-replay games (any condition, incl. hidden paddle) and compares them
   with results/*.csv. These players seed everything, so the replay must be identical.
2. Fixed rule and random player: the engine does not seed NumPy's global generator for them (it is used
   to serve the ball), so their games differ between runs. Here they are run
   (a) unseeded, as in the main results, and (b) with np.random.seed(seed) set at the start of each game,
   twice, to show that seeding makes them exactly reproducible.
Usage: python rerun_checks.py <engine_dir> <out_dir> <part>   (part = dynaq | seeded | unseeded)
Each game runs in its own fresh process, as in the main experiment."""
import os, sys, csv, multiprocessing as mp
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "code"))

def game(args):
    engine, player, cond, seed, seeded = args
    os.environ["ADAPTIVE_REPO"] = engine
    import numpy as np, noise_lib as nl
    nl.REPO = engine
    rr = nl._setup_engine()
    if seeded:
        np.random.seed(seed)
    base = rr.BASELINES[player](seed)
    kw = {"hidden": {"hide_paddle": True}, "clean": {}}.get(cond)
    if kw is None:
        k, v = cond[:-2], int(cond[-2:])
        kw = {("eye_noise" if k == "eye" else "hand_noise"): v / 100}
    p = nl.make_noisy_player(rr, base, seed, **kw) if player not in ("Random",) else base
    d = rr.run_seed(p, seed=seed)
    w = d.groupby("half").hit_count.mean()
    return dict(player=player, condition=cond, seed=seed, seeded=seeded, early=float(w.get(0.0)), later=float(w.get(1.0)))

if __name__ == "__main__":
    engine, out, part = sys.argv[1], sys.argv[2], sys.argv[3]
    os.makedirs(out, exist_ok=True)
    seeds5 = [0, 17, 42, 73, 99]
    if part == "dynaq":
        jobs = [(engine, "DynaQ", c, s, False) for c in ["clean", "eye40", "hand30", "eye76", "hidden"] for s in seeds5] + \
               [(engine, "DynaQ-replay", c, s, False) for c in ["clean", "eye25", "hand69", "eye74", "hidden"] for s in seeds5]
    elif part == "seeded":
        jobs = [(engine, pl, c, s, True) for rep in (1, 2) for pl, c, ss in
                [("Heuristic", "eye77", range(100)), ("Random", "clean", range(100)), ("Heuristic", "clean", range(30))] for s in ss]
        jobs = [j + (rep,) for rep in (1, 2) for j in [(engine, pl, c, s, True) for pl, c, ss in
                [("Heuristic", "eye77", range(100)), ("Random", "clean", range(100)), ("Heuristic", "clean", range(30))] for s in ss]]
    else:
        jobs = [(engine, "Random", "clean", s, False) for s in range(100)]
    f = os.path.join(out, f"rerun_{part}.csv")
    rows = []
    with mp.get_context("spawn").Pool(2, maxtasksperchild=1) as pool:
        for r, j in zip(pool.imap(game, [j[:5] for j in jobs]), jobs):
            if len(j) == 6: r["repeat"] = j[5]
            rows.append(r)
    with open(f, "w", newline="") as fh:
        w = csv.DictWriter(fh, list(rows[0].keys())); w.writeheader(); w.writerows(rows)
    print("saved", f, len(rows))

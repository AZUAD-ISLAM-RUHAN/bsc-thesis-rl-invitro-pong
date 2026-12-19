"""Ball-only control, extended (item 4 of the 23 Nov review).
Constant-action players (always 0/1/2) plus Rule A and Rule B, 100 seeds each,
fresh process per game, np.random.seed(seed) before each game.
Engine action meanings: 0 = +10 push, 1 = -10 push, 2 = no push."""
import os, sys, csv, multiprocessing as mp, numpy as np
os.environ.setdefault("ADAPTIVE_REPO", os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..", "adaptive-behaviour")))
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "code"))
OUT = os.path.join(ROOT, "results", "checks", "ball_only_control_v2.csv")
def job(a):
    name, seed = a
    import noise_lib as nl
    rr = nl._setup_engine(); np.random.seed(seed)
    class P(rr.Policy):
        def act(s, o):
            if name.startswith("always"): return int(name[-1])
            low = o[1] < 4
            if name == "ruleA": return 1 if low else 2
            return 2 if low else 1          # ruleB
    d = rr.run_seed(P(), seed=seed)
    return dict(policy=name, seed=seed, later=float(d[d.half == 1].hit_count.mean()),
                early=float(d[d.half == 0].hit_count.mean()))
if __name__ == "__main__":
    done = set()
    if os.path.exists(OUT):
        for r in csv.DictReader(open(OUT)): done.add((r["policy"], int(r["seed"])))
    else:
        csv.DictWriter(open(OUT, "w", newline=""), ["policy","seed","early","later"]).writeheader()
    jobs = [(n, s) for s in range(100) for n in ["always0","always1","always2","ruleA","ruleB"] if (n, s) not in done]
    with mp.get_context("spawn").Pool(2, maxtasksperchild=1) as p:
        for i, r in enumerate(p.imap_unordered(job, jobs), 1):
            with open(OUT, "a", newline="") as f: csv.DictWriter(f, ["policy","seed","early","later"]).writerow(r)
            if i % 25 == 0: print(i, flush=True)

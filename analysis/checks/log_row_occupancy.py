"""Row-occupancy log (supports the row-7 / paddle-row statement in Section 2.2).
Clean games, fresh process per game. Records every observation passed to the
player's act() and learn() calls and counts how often each ball row and paddle
row occurs. Output: results/checks/row_occupancy.csv (one row per game)."""
import os, sys, csv, multiprocessing as mp, numpy as np
os.environ.setdefault("ADAPTIVE_REPO", os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..", "adaptive-behaviour")))
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "code"))
OUT = os.path.join(ROOT, "results", "checks", "row_occupancy.csv")
FIELDS = ["player", "seed", "n_obs"] + [f"ball_row{i}" for i in range(8)] + [f"paddle_row{i}" for i in range(8)]
def job(a):
    name, seed = a
    import noise_lib as nl
    rr = nl._setup_engine()
    base = rr.BASELINES[name](seed)
    ball = np.zeros(8, int); pad = np.zeros(8, int)
    class Logger(rr.Policy):
        def _rec(s, o):
            ball[int(o[1])] += 1; pad[int(o[2])] += 1
        def start_episode(s): base.start_episode()
        def act(s, o): s._rec(o); return base.act(o)
        def learn(s, o, a, no, hit, done): base.learn(o, a, no, hit, done)
    rr.run_seed(Logger(), seed=seed)
    n = int(ball.sum())
    r = dict(player=name, seed=seed, n_obs=n)
    r.update({f"ball_row{i}": int(ball[i]) for i in range(8)}); r.update({f"paddle_row{i}": int(pad[i]) for i in range(8)})
    return r
if __name__ == "__main__":
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    jobs = [(p, s) for p in ["Heuristic", "DynaQ"] for s in range(5)]
    with mp.get_context("spawn").Pool(2, maxtasksperchild=1) as p, open(OUT, "w", newline="") as f:
        w = csv.DictWriter(f, FIELDS); w.writeheader()
        for r in p.imap_unordered(job, jobs):
            w.writerow(r); f.flush(); print(r["player"], r["seed"], r["n_obs"], flush=True)

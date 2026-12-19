"""Reproducibility check for ball_only_control_v2: rerun a sample of seeds in fresh processes
and compare with the saved results to the last decimal."""
import os, sys, csv, multiprocessing as mp
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "analysis", "rq3"))
from ball_only_control_v2 import job
OUT = os.path.join(ROOT, "results", "checks", "rerun_ball_only_v2.csv")
if __name__ == "__main__":
    arg = sys.argv[1] if len(sys.argv) > 1 else "0,7,13,21,34,42,55,68,81,99"
    seeds = list(range(100)) if arg == "all" else [int(s) for s in arg.split(",")]
    jobs = [(n, s) for s in seeds for n in ["always0", "always1", "always2", "ruleA", "ruleB"]]
    with mp.get_context("spawn").Pool(2, maxtasksperchild=1) as p:
        rows = list(p.imap_unordered(job, jobs))
    with open(OUT, "w", newline="") as f:
        w = csv.DictWriter(f, ["policy", "seed", "early", "later"]); w.writeheader(); w.writerows(rows)
    saved = {(r["policy"], int(r["seed"])): r for r in csv.DictReader(open(os.path.join(ROOT, "results", "checks", "ball_only_control_v2.csv")))}
    same = sum(abs(float(saved[(r["policy"], r["seed"])]["later"]) - r["later"]) < 1e-12 and abs(float(saved[(r["policy"], r["seed"])]["early"]) - r["early"]) < 1e-12 for r in rows)
    print(f"identical: {same}/{len(rows)}")
    import pandas as pd
    print(pd.DataFrame(rows).groupby("policy").later.mean().round(3).to_string())

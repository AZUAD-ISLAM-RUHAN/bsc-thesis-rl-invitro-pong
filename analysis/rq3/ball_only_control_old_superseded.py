# SUPERSEDED (26 Nov 2026): pool.map packed several games into one process. Use ball_only_control_v2.py.
import os, sys, multiprocessing as mp, numpy as np
os.environ.setdefault("ADAPTIVE_REPO", os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..", "adaptive-behaviour")))  # or set ADAPTIVE_REPO yourself
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "code"))
def job(a):
    name, seed = a
    import noise_lib as nl
    rr=nl._setup_engine(); np.random.seed(seed)
    class BallOnly(rr.Policy):
        def __init__(s, sign, stay=False): s.sign=sign; s.stay=stay
        def act(s, o):
            if s.stay: return rr.STAY
            low = o[1] < 4
            return (rr.UP if low else rr.DOWN) if s.sign>0 else (rr.DOWN if low else rr.UP)
    pol={"stay":BallOnly(1,True),"ball_only_A":BallOnly(1),"ball_only_B":BallOnly(-1),"random":rr.RandomPolicy(seed)}[name]
    starts=[]; orig=pol.start_episode; env=rr.get_env()
    d=rr.run_seed(pol,seed=seed)
    return name, float(d[d.half==1].hit_count.mean())
if __name__=="__main__":
    jobs=[(n,s) for n in ["stay","ball_only_A","ball_only_B","random"] for s in range(30)]
    with mp.get_context("spawn").Pool(2,maxtasksperchild=1) as p: r=p.map(job,jobs)
    import pandas as pd; df=pd.DataFrame(r,columns=["policy","later"]); df.to_csv(os.path.join(ROOT, "results", "checks", "ball_only_control.csv"), index=False); print(df.groupby("policy").later.agg(["mean","std","count"]).round(3))

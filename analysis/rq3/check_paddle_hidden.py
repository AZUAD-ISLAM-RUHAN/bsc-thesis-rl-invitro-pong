import sys, os, json, multiprocessing as mp
os.environ.setdefault("ADAPTIVE_REPO", os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..", "adaptive-behaviour")))  # or set ADAPTIVE_REPO yourself
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "code"))
def job(seed):
    import noise_lib as nl
    rr=nl._setup_engine(); base=rr.BASELINES["DynaQ"](seed)
    seen=[]; real=[]
    oa, ol = base.act, base.learn
    base.act=lambda o: (seen.append(tuple(o)), oa(o))[1]
    base.learn=lambda o,a,n,h,d: (seen.append(tuple(n)), ol(o,a,n,h,d))[1]
    p=nl.make_noisy_player(rr,base,seed,hide_paddle=True)
    olook=p.look; p.look=lambda obs:(real.append(int(obs[2])), olook(obs))[1]
    d=rr.run_seed(p,seed=seed)
    return seed, float(d[d.half==1].hit_count.mean()), sorted({s[2] for s in seen}), len(set(real)), len(seen)
if __name__=="__main__":
    import pandas as pd
    t=pd.read_csv(os.path.join(ROOT, "results", "DynaQ.csv")); t=t[t.condition=="hidden"].set_index("seed").later
    with mp.get_context("spawn").Pool(2,maxtasksperchild=1) as pool:
        for s,m,pv,nreal,n in pool.map(job,[0,1,2]):
            print(f"seed {s}: later {m:.4f} vs notebook {t[s]:.4f} | paddle values the agent saw {pv} | distinct real paddle rows {nreal} | states {n}")

"""Statistics for the noise experiment, following Paul et al. v2 (Statistical framework):
- replicate-level bootstrap: agents resampled by seed, cultures resampled by chip
- Benjamini-Hochberg correction across each family of tests
- three-way outcome: different / equivalent (CI inside +/- margin) / inconclusive
"""
import numpy as np, pandas as pd

ORDER = ["clean","eye05","eye10","eye15","eye25","eye40","hand05","hand10","hand20","hand30","relative"]
B = 20000

def bh(p):
    p = np.asarray(p, float); n = len(p); o = np.argsort(p)
    q = np.empty(n); prev = 1.0
    for rank, i in enumerate(o[::-1]):
        k = n - rank
        prev = min(prev, p[i] * n / k); q[i] = prev
    return q

def hedges_g(a, b):
    na, nb = len(a), len(b)
    sp = np.sqrt(((na-1)*a.var(ddof=1) + (nb-1)*b.var(ddof=1)) / (na+nb-2))
    J = 1 - 3 / (4*(na+nb) - 9)
    return J * (a.mean() - b.mean()) / sp

def culture_sessions(osf_csv):
    d = pd.read_csv(osf_csv)
    out = {}
    for g, name, excl in [(0, "MCC", []), (2, "HCC", [7282])]:
        x = d[(d.group == g) & (~d.chip_id.isin(excl)) & (d.half == 1)]
        s = x.groupby(["chip_id", "date", "session_num"]).hit_count.mean().reset_index()
        out[name] = {c: s[s.chip_id == c].hit_count.values for c in s.chip_id.unique()}
    return out

def boot_culture(chips, rng):
    keys = list(chips)
    return np.array([np.concatenate([chips[k] for k in rng.choice(keys, len(keys))]).mean() for _ in range(B)])

def boot_agent(vals, rng):
    idx = rng.integers(0, len(vals), (B, len(vals)))
    return vals[idx].mean(1)

def two_sided_p(diff_boot):
    return min(1.0, 2 * min((diff_boot <= 0).mean(), (diff_boot >= 0).mean()))

def analyse(agent_csvs, osf_csv, margin=0.10, seed=0):
    rng = np.random.default_rng(seed)
    cult = culture_sessions(osf_csv)
    cboot = {k: boot_culture(v, rng) for k, v in cult.items()}
    cvals = {k: np.concatenate(list(v.values())) for k, v in cult.items()}
    agents = pd.concat([pd.read_csv(f) for f in agent_csvs])

    # A) every agent condition against each culture
    rowsA = []
    for (pl, c), g in agents.groupby(["player", "condition"]):
        a = g.later.values; ab = boot_agent(a, rng)
        for cu in ["HCC", "MCC"]:
            db = ab - cboot[cu]; lo, hi = np.percentile(db, [2.5, 97.5])
            rowsA.append(dict(player=pl, condition=c, culture=cu, agent=a.mean(), culture_mean=cvals[cu].mean(),
                              diff=a.mean() - cvals[cu].mean(), lo=lo, hi=hi,
                              g=hedges_g(a, cvals[cu]), p=two_sided_p(db)))
    A = pd.DataFrame(rowsA); A["p_adj"] = bh(A.p)
    A["outcome"] = np.where(A.p_adj < 0.05, "different",
                   np.where((A.lo > -margin) & (A.hi < margin), "equivalent", "inconclusive"))

    # B) every noise condition against the same player's clean run
    rowsB = []
    for pl, gp in agents.groupby("player"):
        clean = gp[gp.condition == "clean"].later.values; cb = boot_agent(clean, rng)
        for c, g in gp.groupby("condition"):
            if c == "clean": continue
            a = g.later.values; db = boot_agent(a, rng) - cb; lo, hi = np.percentile(db, [2.5, 97.5])
            rowsB.append(dict(player=pl, condition=c, clean=clean.mean(), noisy=a.mean(),
                              change=a.mean() - clean.mean(), lo=lo, hi=hi,
                              pct=100 * (a.mean() - clean.mean()) / clean.mean(), p=two_sided_p(db)))
    Bt = pd.DataFrame(rowsB); Bt["p_adj"] = bh(Bt.p)
    Bt["outcome"] = np.where(Bt.p_adj < 0.05, "changed", "no detectable change")

    for T in (A, Bt):
        T["condition"] = pd.Categorical(T.condition, ORDER, ordered=True)
    A = A.sort_values(["player", "condition", "culture"]); Bt = Bt.sort_values(["player", "condition"])
    return A, Bt, {k: (cvals[k].mean(), *np.percentile(v, [2.5, 97.5])) for k, v in cboot.items()}

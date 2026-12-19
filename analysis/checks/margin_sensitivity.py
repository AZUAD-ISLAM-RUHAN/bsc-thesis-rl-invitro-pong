"""Equivalence-margin sensitivity (limitation 6): recounts the 120 levelwise
comparisons with HCC for margins 0.05, 0.10 and 0.15. 'Better' uses the
BH-adjusted p-value and does not depend on the margin."""
import os, pandas as pd
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
d = pd.read_csv(os.path.join(ROOT, "stats", "rq2_levelwise_vs_HCC.csv"))
def lab(r, m):
    if r.p_adj < 0.05: return "better" if r.lo > 0 else "worse"
    return "equivalent" if (r.lo > -m and r.hi < m) else "inconclusive"
rows = []
for m in (0.05, 0.10, 0.15):
    L = d.apply(lambda r: lab(r, m), axis=1)
    rows.append(dict(margin=m, **{k: int((L == k).sum()) for k in ["better", "equivalent", "inconclusive", "worse"]}))
out = pd.DataFrame(rows); print(out.to_string(index=False))
out.to_csv(os.path.join(ROOT, "stats", "margin_sensitivity.csv"), index=False)

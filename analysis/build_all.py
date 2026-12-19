"""Rebuild every table, figure and number used in the thesis from the saved results.

Usage (from the repository root):
    python analysis/build_all.py            # writes build/figures, build/tables, build/numbers.json

Needs:
    results/*.csv                         (in this repository)
    data/in_vitro_cells_sentience.csv     (DishBrain culture data, OSF https://osf.io/cnpzf/)
    results/checks/rerun_checks.csv       (optional; made by analysis/reruns/rerun_checks.py)

Everything that involves random resampling uses a fixed seed, so the output is identical on
every run. The script also checks that its statistics equal the saved tables in stats/ and
stops with an error if they do not.
"""
import os, sys, re, json, tempfile
import numpy as np, pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from scipy.optimize import curve_fit

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, os.path.join(ROOT, "code"))
import thesis_stats as ts, levels

RES = os.path.join(ROOT, "results")
STATS = os.path.join(ROOT, "stats")
OSF = os.path.join(ROOT, "data", "in_vitro_cells_sentience.csv")
OUT = os.path.join(ROOT, "build")
FIG = os.path.join(OUT, "figures"); TAB = os.path.join(OUT, "tables")
os.makedirs(FIG, exist_ok=True); os.makedirs(TAB, exist_ok=True)
if not os.path.exists(OSF):
    sys.exit(f"Culture data not found at {OSF}. Download in_vitro_cells_sentience.csv from https://osf.io/cnpzf/")

PLAYERS = ["Heuristic", "DynaQ", "DynaQ-replay"]
NAME = {"Heuristic": "Fixed rule", "DynaQ": "DynaQ", "DynaQ-replay": "DynaQ-replay"}
COL = {"Heuristic": "#1a9e77", "DynaQ": "#2a78d6", "DynaQ-replay": "#e0603a",
       "HCC": "#b07d1a", "MCC": "#555555", "Random": "#999999"}
plt.rcParams.update({"font.size": 9, "axes.spines.top": False, "axes.spines.right": False,
                     "font.family": "DejaVu Sans"})
N = {}                                      # every number the thesis quotes ends up here

def r(x, d=3): return float(round(float(x), d))
def ci(v, seed=0, B=20000):
    b = v[np.random.default_rng(seed).integers(0, len(v), (B, len(v)))].mean(1)
    return float(np.percentile(b, 2.5)), float(np.percentile(b, 97.5))
def same(new, old, cols, what):
    ok = np.allclose(new[cols].values.astype(float), old[cols].values.astype(float), atol=1e-9, equal_nan=True)
    if not ok: sys.exit(f"MISMATCH with saved table: {what}")
    print("  matches saved", what)
def tex_write(name, s):
    """Write only the table rows; captions and headers stay in the thesis source."""
    s = s.strip("\n")
    if "\\endfoot" in s:
        s = s.split("\\endfoot", 1)[1].split("\\end{longtable}", 1)[0]
    elif "\\toprule" in s:
        body = s.split("\\toprule", 1)[1]
        body = body.split("\\midrule", 1)[1]
        s = body.rsplit("\\bottomrule", 1)[0]
    s = re.sub(r"(?<![\w$\-])-(\d)", r"$-$\1", s)          # typographic minus for negative numbers
    lines = [l.strip() for l in s.strip().splitlines() if l.strip()]
    open(os.path.join(TAB, name), "w").write("\n".join(lines) + "\n")
def pct(c):
    m = re.match(r"(eye|hand)(\d+)$", c); return f"{'Eye' if m.group(1) == 'eye' else 'Hand'} {int(m.group(2))}\\%"

# ------------------------------------------------------------------ data
D = {}
for p in PLAYERS:
    d = pd.read_csv(os.path.join(RES, p + ".csv"))
    lv = d.condition.str.extract(r"^(eye|hand)(\d+)$")
    D[p] = d.assign(kind=lv[0], x=pd.to_numeric(lv[1]))
RAND = pd.read_csv(os.path.join(RES, "random_floor_check.csv")).sort_values("seed").later.values
cult = ts.culture_sessions(OSF)
cvals = {k: np.concatenate(list(v.values())) for k, v in cult.items()}
raw = pd.read_csv(OSF)

# integrity
for p, d in D.items():
    g = d.groupby("condition").seed.agg(["nunique", "count", "min", "max"])
    assert ((g["nunique"] == 100) & (g["count"] == 100) & (g["min"] == 0) & (g["max"] == 99)).all(), p
N["games"] = {p: len(d) for p, d in D.items()}
N["games"]["Random"] = len(RAND)
N["games_total"] = sum(N["games"].values())
N["levels"] = {p: {k: int(d[d.kind == k].x.nunique()) for k in ("eye", "hand")} for p, d in D.items()}
N["level_ranges"] = {p: {k: [int(d[d.kind == k].x.min()), int(d[d.kind == k].x.max())] for k in ("eye", "hand")} for p, d in D.items()}
N["noise_levels_total"] = int(sum(v["eye"] + v["hand"] for v in N["levels"].values()))
N["max_noise_rate_gap_pp"] = r(max(
    max((d[d.kind == "eye"].groupby("x").eye_rate.mean() * 100 - d[d.kind == "eye"].groupby("x").x.first()).abs().max(),
        (d[d.kind == "hand"].groupby("x").hand_rate.mean() * 100 - d[d.kind == "hand"].groupby("x").x.first()).abs().max())
    for d in D.values()), 2)
N["seconds_median"] = {p: r(d.seconds.median(), 1) for p, d in D.items()}

# ------------------------------------------------------------------ cultures (Table 3 of Paul et al.)
for g, name, excl in [(0, "MCC", []), (2, "HCC", [7282])]:
    x = raw[(raw.group == g) & (~raw.chip_id.isin(excl))]
    later = x[x.half == 1]
    N[f"{name}_chips"] = int(later.chip_id.nunique())
    N[f"{name}_sessions"] = int(later.groupby(["chip_id", "date", "session_num"]).ngroups)
    N[f"{name}_rallies"] = int(len(x))                 # all rallies, both windows (as in Paul et al. Table 3)
    N[f"{name}_rallies_later"] = int(len(later))
    N[f"{name}_mean"] = r(cvals[name].mean())
    s = x.groupby(["chip_id", "date", "session_num", "half"]).hit_count.mean().unstack()
    N[f"{name}_early"], N[f"{name}_later"] = r(s[0.0].mean()), r(s[1.0].mean())
cb0 = {k: ts.boot_culture(v, np.random.default_rng(0)) for k, v in cult.items()}
for k in cult: N[f"{k}_ci"] = [r(np.percentile(cb0[k], 2.5)), r(np.percentile(cb0[k], 97.5))]

# ------------------------------------------------------------------ RQ1
clean = {p: D[p][D[p].condition == "clean"] for p in PLAYERS}
N["clean"] = {p: r(clean[p].later.mean()) for p in PLAYERS}
N["clean_ci"] = {p: [r(x) for x in ci(clean[p].later.values)] for p in PLAYERS}
N["random_mean"] = r(RAND.mean()); N["random_ci"] = [r(x) for x in ci(RAND)]
N["clean_early"] = {p: r(clean[p].early.mean()) for p in PLAYERS}
for p in ["DynaQ", "DynaQ-replay"]:
    v = clean[p].later.values
    N[f"{p}_seeds_below_random"] = int((v < RAND.mean()).sum())
    N[f"{p}_seeds_below_HCC"] = int((v < cvals["HCC"].mean()).sum())
for k in ("HCC", "MCC"):
    N[f"{k}_sessions_below_random"] = int((cvals[k] < RAND.mean()).sum())
N["culture_sessions_total"] = N["HCC_sessions"] + N["MCC_sessions"] if "HCC_sessions" in N else None
N["pct_above_HCC"] = {p: r(100 * (N["clean"][p] / N["HCC_mean"] - 1), 0) for p in ["DynaQ", "DynaQ-replay"]}
N["fixed_times_HCC"] = r(N["clean"]["Heuristic"] / N["HCC_mean"], 1)
N["process_gap_vs_HCC_gap"] = None
N["fixed_clean_min"], N["fixed_clean_max"] = r(clean["Heuristic"].later.min(), 1), r(clean["Heuristic"].later.max(), 1)

PAUL_S5 = {  # Paul et al., arXiv:2508.06980v2, Table S5 (later-window rally length, 95% CI)
    "Heuristic": (12.07, 11.28, 12.89), "DynaQ": (1.17, 1.10, 1.24), "DynaQ-replay": (1.04, 1.00, 1.09),
    "Random": (0.80, 0.77, 0.83), "HCC": (0.88, 0.82, 0.95), "MCC": (0.85, 0.81, 0.91)}

def f2(x): return f"{x:.2f}"
rows = [("Fixed rule", f"{N['clean']['Heuristic']:.2f}", N["clean_ci"]["Heuristic"], PAUL_S5["Heuristic"]),
        ("DynaQ", f"{N['clean']['DynaQ']:.3f}", N["clean_ci"]["DynaQ"], PAUL_S5["DynaQ"]),
        ("DynaQ-replay", f"{N['clean']['DynaQ-replay']:.3f}", N["clean_ci"]["DynaQ-replay"], PAUL_S5["DynaQ-replay"]),
        ("Random", f"{N['random_mean']:.3f}", N["random_ci"], PAUL_S5["Random"])]
body = "\n".join(f"\t\t{a} & {m} [{f2(c[0])}, {f2(c[1])}] & {p[0]:.2f} [{p[1]:.2f}, {p[2]:.2f}] \\\\" for a, m, c, p in rows)
for k, lab in [("HCC", f"Human cultures (HCC), {N['HCC_chips']} chips, {N['HCC_sessions']} sessions"),
               ("MCC", f"Mouse cultures (MCC), {N['MCC_chips']} chips, {N['MCC_sessions']} sessions")]:
    body += ("\n\t\t\\midrule" if k == "HCC" else "") + f"\n\t\t{lab} & {N[k+'_mean']:.2f} [{f2(N[k+'_ci'][0])}, {f2(N[k+'_ci'][1])}] & {PAUL_S5[k][0]:.2f} [{PAUL_S5[k][1]:.2f}, {PAUL_S5[k][2]:.2f}] \\\\"
tex_write("tab_rq1.tex", r"""
\begin{table}[ht]
	\centering
	\caption{Noise-free scores: this thesis compared with Paul et al.\ (Table~S5 of \cite{paul2025simulating}).}
	\label{tab:rq1}
	\begin{tabular}{lcc}
		\toprule
		Player or culture & This thesis & Paul et al. \\
		\midrule
""" + body + r"""
		\bottomrule
	\end{tabular}
\end{table}""")

# Appendix B: comparison with Table S5, with labels
def label(ours_mean, ours_lo, ours_hi, paul):
    if round(ours_mean, 2) == paul[0]: return "same mean (2 d.p.)"
    if paul[1] <= ours_mean <= paul[2] and ours_lo <= paul[0] <= ours_hi: return "each mean inside the other's interval"
    if ours_lo <= paul[2] and paul[1] <= ours_hi: return "intervals overlap"
    return "different"
cmp_rows = []
for key, nm, m, c in [("Heuristic", "Fixed rule", N["clean"]["Heuristic"], N["clean_ci"]["Heuristic"]),
                      ("DynaQ", "DynaQ", N["clean"]["DynaQ"], N["clean_ci"]["DynaQ"]),
                      ("DynaQ-replay", "DynaQ-replay", N["clean"]["DynaQ-replay"], N["clean_ci"]["DynaQ-replay"]),
                      ("Random", "Random", N["random_mean"], N["random_ci"]),
                      ("HCC", "Human cultures (HCC)", N["HCC_mean"], N["HCC_ci"]),
                      ("MCC", "Mouse cultures (MCC)", N["MCC_mean"], N["MCC_ci"])]:
    lab = label(m, c[0], c[1], PAUL_S5[key]); cmp_rows.append((key, lab))
    N[f"S5_label_{key}"] = lab
body = "\n".join(f"\t\t{nm} & {m:.3f} [{c[0]:.3f}, {c[1]:.3f}] & {PAUL_S5[k][0]:.2f} [{PAUL_S5[k][1]:.2f}, {PAUL_S5[k][2]:.2f}] & {N['S5_label_'+k]} \\\\"
                 for k, nm, m, c in [("Heuristic", "Fixed rule", N["clean"]["Heuristic"], N["clean_ci"]["Heuristic"]),
                                     ("DynaQ", "DynaQ", N["clean"]["DynaQ"], N["clean_ci"]["DynaQ"]),
                                     ("DynaQ-replay", "DynaQ-replay", N["clean"]["DynaQ-replay"], N["clean_ci"]["DynaQ-replay"]),
                                     ("Random", "Random", N["random_mean"], N["random_ci"]),
                                     ("HCC", "Human cultures (HCC)", N["HCC_mean"], N["HCC_ci"]),
                                     ("MCC", "Mouse cultures (MCC)", N["MCC_mean"], N["MCC_ci"])])
tex_write("tab_s5_compare.tex", r"""
\begin{table}[ht]
	\centering
	\caption{Our noise-free results compared with Table~S5 of Paul et al.\ \cite{paul2025simulating}, with 95\% bootstrap intervals. ``Same mean'' means the two means agree when rounded to two decimal places, the precision of the published table.}
	\label{tab:s5compare}
	\small
	\begin{tabular}{lccl}
		\toprule
		Group & This thesis & Paul et al. & Agreement \\
		\midrule
""" + body + r"""
		\bottomrule
	\end{tabular}
\end{table}""")

# ------------------------------------------------------------------ Week-2 statistics (planned levels)
tmp = []
for p in ["DynaQ", "DynaQ-replay", "Heuristic"]:
    f = os.path.join(tempfile.gettempdir(), f"wk2_{p}.csv"); D[p][D[p].condition.isin(levels.STEP8[p])].drop(columns=["kind", "x"]).to_csv(f, index=False); tmp.append(f)
ts.ORDER = ["clean", "eye05", "eye10", "eye15", "eye25", "eye40", "hand05", "hand10", "hand20", "hand30", "relative"]
A2, B2, C2 = ts.analyse(tmp, OSF)
same(A2.reset_index(drop=True), pd.read_csv(os.path.join(STATS, "week2_agent_vs_culture.csv")), ["agent", "diff", "lo", "hi", "p_adj"], "stats/week2_agent_vs_culture.csv")
same(B2.reset_index(drop=True), pd.read_csv(os.path.join(STATS, "week2_noise_vs_clean.csv")), ["clean", "noisy", "change", "lo", "hi", "p_adj"], "stats/week2_noise_vs_clean.csv")
A2n = A2[A2.condition.astype(str) != "clean"]
N["wk2_culture_comparisons"] = int(len(A2n)); N["wk2_culture_different"] = int((A2n.outcome == "different").sum())
N["wk2_culture_worse"] = int(((A2n.outcome == "different") & (A2n["diff"] < 0)).sum())
ex = A2n[A2n.outcome != "different"]
N["wk2_exceptions"] = [dict(player=e.player, condition=str(e.condition), culture=e.culture, agent=r(e.agent), diff=r(e.diff, 2), lo=r(e.lo, 2), hi=r(e.hi, 2), outcome=e.outcome) for e in ex.itertuples()]
rows = []
for c in ["eye05", "eye10", "eye15", "eye25", "eye40", "hand05", "hand10", "hand20", "hand30", "relative"]:
    cells = []
    for p in PLAYERS:
        b = B2[(B2.player == p) & (B2.condition.astype(str) == c)]
        if len(b) == 0: cells += ["--", "--"]; continue
        b = b.iloc[0]; ch = f"{b.pct:+.0f}\\%".replace("-", "$-$")
        if ch in ("+0\\%", "$-$0\\%"): ch = "0\\%"
        cells += [f"{b.noisy:.3f}", f"\\textbf{{{ch}}}" if b.p_adj < 0.05 else ch]
        N.setdefault("wk2", {}).setdefault(p, {})[c] = dict(score=r(b.noisy, 4), pct=r(b.pct, 1), p_adj=r(b.p_adj, 4))
    rows.append(("Relative view" if c == "relative" else pct(c)) + " & " + " & ".join(cells) + " \\\\")
tex_write("tab_week2.tex", r"""
\begin{table}[ht]
	\centering
	\caption{Score and change from each player's noise-free score at the planned noise levels. Bold: significant after Benjamini--Hochberg correction (adjusted $p < 0.05$).}
	\label{tab:week2}
	\small
	\begin{tabular}{lrrrrrr}
		\toprule
		& \multicolumn{2}{c}{Fixed rule (clean """ + f"{N['clean']['Heuristic']:.2f}" + r""")} & \multicolumn{2}{c}{DynaQ (clean """ + f"{N['clean']['DynaQ']:.3f}" + r""")} & \multicolumn{2}{c}{DynaQ-replay (clean """ + f"{N['clean']['DynaQ-replay']:.3f}" + r""")} \\
		Condition & Score & Change & Score & Change & Score & Change \\
		\midrule
""" + "\n".join("\t\t" + x for x in rows) + r"""
		\bottomrule
	\end{tabular}
\end{table}""")

# ------------------------------------------------------------------ RQ2: every level vs HCC (one family)
rng = np.random.default_rng(0)
cbH = ts.boot_culture(cult["HCC"], rng)
rows = []
for p in PLAYERS:
    d = D[p]
    for kind in ["eye", "hand"]:
        for x, g in d[d.kind == kind].groupby("x"):
            a = g.later.values; db = ts.boot_agent(a, rng) - cbH; lo, hi = np.percentile(db, [2.5, 97.5])
            rows.append(dict(player=p, noise=kind, level=int(x), mean=a.mean(), lo=lo, hi=hi, p=ts.two_sided_p(db)))
LV = pd.DataFrame(rows); LV["p_adj"] = ts.bh(LV.p)
LV["lab"] = np.where(LV.p_adj < 0.05, np.where(LV.lo > 0, "A", "B"), np.where((LV.lo > -0.1) & (LV.hi < 0.1), "=", "?"))
same(LV, pd.read_csv(os.path.join(STATS, "rq2_levelwise_vs_HCC.csv")), ["mean", "lo", "hi", "p", "p_adj"], "stats/rq2_levelwise_vs_HCC.csv")
N["rq2_counts"] = {k: int(v) for k, v in LV.lab.value_counts().items()}
BP = []
for (p, k), g in LV.groupby(["player", "noise"], sort=False):
    st = int(g[~((g.p_adj < 0.05) & (g.lo > 0))].level.min())
    m = D[p][D[p].kind == k].groupby("x").later.mean()
    mb = int(min(x for x, v in m.items() if v < 0.88))
    top = int(m.index.max())
    prev = int(g[g.level < st].level.max())
    reb = sorted(int(x) for x in g[(g.level > st) & (g.p_adj < 0.05) & (g.lo > 0)].level)
    BP.append(dict(player=p, noise=k, statistical=st, prev_tested=prev, better_again=reb, mean_below=mb, mean_there=r(m[mb]), highest=top, mean_highest=r(m[top])))
N["breaking_points"] = BP
N["highest_level_scores"] = [b["mean_highest"] for b in BP]
# bootstrap-seed robustness of the statistical breaking points
rob = {}
for seed in (1, 2, 3):
    rg = np.random.default_rng(seed); cbs = ts.boot_culture(cult["HCC"], rg); rr_ = []
    for p in PLAYERS:
        d = D[p]
        for kind in ["eye", "hand"]:
            for x, g in d[d.kind == kind].groupby("x"):
                db = ts.boot_agent(g.later.values, rg) - cbs
                rr_.append((p, kind, int(x), np.percentile(db, 2.5), ts.two_sided_p(db)))
    t = pd.DataFrame(rr_, columns=["p", "k", "x", "lo", "pv"]); t["q"] = ts.bh(t.pv); t["A"] = (t.q < .05) & (t.lo > 0)
    rob[seed] = [int(g[~g.A].x.min()) for _, g in t.groupby(["p", "k"], sort=False)]
N["breaking_points_other_seeds"] = rob
N["breaking_points_stable"] = all(v == [b["statistical"] for b in BP] for v in rob.values())
dq = D["DynaQ"][D["DynaQ"].kind == "eye"].groupby("x").later.mean()
N["DynaQ_eye_40_75_range"] = [r(dq[(dq.index >= 40) & (dq.index <= 75)].min(), 2), r(dq[(dq.index >= 40) & (dq.index <= 75)].max(), 2)]
dr = D["DynaQ-replay"][D["DynaQ-replay"].kind == "eye"].groupby("x").later.mean()
N["DQR_eye_71_74"] = [r(dr[x]) for x in (71, 72, 73, 74)]

body = "\n".join(f"\t\t{NAME[b['player']]} & {'observation' if b['noise']=='eye' else 'action'} & {b['prev_tested']}\\% & {b['statistical']}\\%{'$^{a}$' if (b['player'],b['noise'])==('Heuristic','eye') else ('$^{b}$' if (b['player'],b['noise'])==('DynaQ-replay','hand') else '')} & {b['mean_below']}\\% & {b['mean_there']:.3f} \\\\" for b in BP)
tex_write("tab_rq2.tex", r"""
\begin{table}[ht]
	\centering
	\caption{Breaking points. \emph{Statistical}: first level at which the player is no longer significantly better than HCC. \emph{Mean}: first level, at 1\% resolution, with an average below 0.88, and the average at that level.}
	\label{tab:rq2}
	\begin{tabular}{llccc}
		\toprule
		Player & Noise & Statistical & Mean $< 0.88$ & Average at that level \\
		\midrule
""" + body + r"""
		\bottomrule
	\end{tabular}
\end{table}""")

out = {"A": "better", "=": "equivalent", "?": "inconclusive", "B": "worse"}
rows = []
for (p, k), g in LV.groupby(["player", "noise"], sort=False):
    for x in g.sort_values("level").itertuples():
        pa = "$<$0.001" if x.p_adj < 0.001 else f"{x.p_adj:.3f}"
        dd = x.mean - cvals["HCC"].mean()
        rows.append(f"{NAME[p]} & {k} & {x.level}\\% & {x.mean:.3f} & {dd:+.3f} [{x.lo:+.3f}, {x.hi:+.3f}] & {pa} & {out[x.lab]} \\\\".replace("+-", "-"))
tex_write("tab_all_levels.tex", r"""
{\small
\begin{longtable}{llrrlll}
\caption{Every noise level compared with human cultures.}\label{tab:all_levels}\\
\toprule
Player & Noise & Level & Mean & Difference vs.\ HCC [95\% CI] & $p_{\mathrm{adj}}$ & Outcome \\
\midrule
\endfirsthead
\toprule
Player & Noise & Level & Mean & Difference vs.\ HCC [95\% CI] & $p_{\mathrm{adj}}$ & Outcome \\
\midrule
\endhead
\bottomrule
\endfoot
""" + "\n".join(rows) + r"""
\end{longtable}
}""")

# ------------------------------------------------------------------ RQ2: crossing-point fits (lines)
WIN5 = {("Heuristic", "eye"): (72, 77), ("Heuristic", "hand"): (90, 95), ("DynaQ", "eye"): (75, 80),
        ("DynaQ", "hand"): (75, 80), ("DynaQ-replay", "eye"): (70, 75), ("DynaQ-replay", "hand"): (65, 70)}
rng = np.random.default_rng(0); B = 5000
saveB = ts.B; ts.B = B
cboot5 = {k: ts.boot_culture(v, rng) for k, v in cult.items()}
cmean = {k: v.mean() for k, v in cvals.items()}
rows = []
for (p, kind), (lo, hi) in WIN5.items():
    d = D[p][D[p].kind == kind]
    means = d.groupby("x").later.mean(); fb = next((x for x, m in means.items() if m < 0.88), None)
    for span in (5, 10, 15):
        w = d[(d.x >= lo - span) & (d.x <= hi)]
        groups = [g.later.values for _, g in w.groupby("x")]; xs = np.array(sorted(w.x.unique()), float)
        def fit(vals):
            X = np.concatenate([np.full(len(v), x) for v, x in zip(vals, xs)]); Y = np.concatenate(vals)
            b1, b0 = np.polyfit(X, Y, 1); return b0, b1
        b0, b1 = fit(groups)
        bb = np.empty((B, 2))
        for i in range(B): bb[i] = fit([v[rng.integers(0, len(v), len(v))] for v in groups])
        o = dict(player=p, noise=kind, fit_window=f"{lo-span}-{hi}%", levels=len(xs), games=len(w),
                 slope_per_10pct=round(b1 * 10, 3), first_level_below_088=fb)
        for cu in ("HCC", "MCC"):
            xa = (cmean[cu] - bb[:, 0]) / bb[:, 1]; xc = (cboot5[cu][:B] - bb[:, 0]) / bb[:, 1]
            o[f"{cu}_crossing"] = round((cmean[cu] - b0) / b1, 1)
            o[f"{cu}_ci_agent"] = f"{np.percentile(xa,2.5):.1f}-{np.percentile(xa,97.5):.1f}"
            o[f"{cu}_ci_agent+culture"] = f"{np.percentile(xc,2.5):.1f}-{np.percentile(xc,97.5):.1f}"
        rows.append(o)
ts.B = saveB
CR = pd.DataFrame(rows)
old = pd.read_csv(os.path.join(STATS, "rq2_crossing_points.csv"))
if not (CR.astype(str).values == old.astype(str).values).all(): sys.exit("MISMATCH with saved table: stats/rq2_crossing_points.csv")
print("  matches saved stats/rq2_crossing_points.csv")
fx = CR[(CR.player == "Heuristic") & (CR.noise == "hand") & (CR.fit_window == "80-95%")].iloc[0]
N["crossing_fits"] = CR.to_dict(orient="records")
N["crossing_fixed_hand_80_95"] = dict(crossing=fx.HCC_crossing, ci_agent=fx.HCC_ci_agent, ci_agent_culture=fx["HCC_ci_agent+culture"])
def width(s):
    a, b = re.match(r"(-?[\d.]+)-(-?[\d.]+)", s).groups(); return float(b) - float(a)
others = CR[~((CR.player == "Heuristic") & (CR.noise == "hand"))]
N["crossing_other_min_width"] = r(min(min(width(s) for s in g.HCC_ci_agent) for _, g in others.groupby(["player", "noise"])), 1)
N["crossing_other_max_width"] = r(max(width(s) for s in others.HCC_ci_agent), 1)

# ------------------------------------------------------------------ RQ2: S-shaped (logistic) fits
def f4(x, top, bot, x0, s): return bot + (top - bot) / (1 + np.exp((x - x0) / s))
rng = np.random.default_rng(1); lg = []
for p in PLAYERS:
    for kind in ["eye", "hand"]:
        s = D[p][D[p].kind == kind]
        G = {0: clean[p].later.values, **{x: g.later.values for x, g in s.groupby("x")}}
        xs = np.array(sorted(G), float)
        def fit(G):
            m = np.array([G[x].mean() for x in xs])
            p0 = [m[0], 0.77, xs[np.argmin(abs(m - 0.88))], 5]
            pr, _ = curve_fit(f4, xs, m, p0=p0, sigma=1 / np.sqrt([len(G[x]) for x in xs]), maxfev=20000,
                              bounds=([0, 0, 0, 0.3], [20, 1.2, 100, 60]))
            return pr
        def cross(pr, c):
            top, bot, x0, sc = pr
            return x0 + sc * np.log((top - bot) / (c - bot) - 1) if bot < c < top else np.nan
        pr = fit(G); cs = []
        for i in range(300):
            try: cs.append(cross(fit({x: v[rng.integers(0, len(v), len(v))] for x, v in G.items()}), cmean["HCC"]))
            except Exception: cs.append(np.nan)
        cs = np.array(cs); okf = np.isfinite(cs).mean()
        lg.append(dict(player=p, noise=kind, fitted_floor=r(pr[1]), crossing=r(cross(pr, cmean["HCC"]), 1),
                       share_of_bootstrap_fits_that_cross=r(okf, 2),
                       ci="n/a" if okf < 0.5 else f"{np.nanpercentile(cs,2.5):.1f}-{np.nanpercentile(cs,97.5):.1f}"))
LG = pd.DataFrame(lg); LG.to_csv(os.path.join(OUT, "rq2_logistic_fits.csv"), index=False)
N["logistic_pairs_without_crossing"] = int(LG.crossing.isna().sum())
N["logistic_pairs_with_bootstrap_crossing_below_half"] = int((LG.share_of_bootstrap_fits_that_cross < 0.5).sum())

# ------------------------------------------------------------------ RQ3
rng = np.random.default_rng(0)
cboot = {k: ts.boot_culture(v, rng) for k, v in cult.items()}
rows = []
for p in ["DynaQ", "DynaQ-replay"]:
    d = D[p]; c = d[d.condition == "clean"].later.values; h = d[d.condition == "hidden"].sort_values("seed").later.values
    cb, hb = ts.boot_agent(c, rng), ts.boot_agent(h, rng); db = hb - cb
    rows.append(dict(player=p, test="hidden vs clean", a=h.mean(), b=c.mean(), diff=h.mean() - c.mean(),
                     lo=np.percentile(db, 2.5), hi=np.percentile(db, 97.5), p=ts.two_sided_p(db)))
    N[f"{p}_hidden"] = r(h.mean()); N[f"{p}_hidden_pct"] = r(100 * (h.mean() - c.mean()) / c.mean(), 1)
    for cu in ["HCC", "MCC"]:
        dc = hb - cboot[cu]
        rows.append(dict(player=p, test=f"hidden vs {cu}", a=h.mean(), b=cvals[cu].mean(), diff=h.mean() - cvals[cu].mean(),
                         lo=np.percentile(dc, 2.5), hi=np.percentile(dc, 97.5), p=ts.two_sided_p(dc)))
R3 = pd.DataFrame(rows); R3["p_adj"] = ts.bh(R3.p)
R3["outcome"] = np.where(R3.p_adj < 0.05, "different", np.where((R3.lo > -0.10) & (R3.hi < 0.10), "equivalent", "inconclusive"))
same(R3, pd.read_csv(os.path.join(STATS, "rq3_hidden_paddle_stats.csv")), ["a", "b", "diff", "lo", "hi", "p", "p_adj"], "stats/rq3_hidden_paddle_stats.csv")
N["rq3"] = [dict(player=x.player, test=x.test, hidden=r(x.a), diff=r(x["diff"], 2), lo=r(x.lo, 2), hi=r(x.hi, 2), p_adj=r(x.p_adj, 3), outcome=x.outcome) for x in R3.iterrows() for x in [x[1]]]
lab = {"hidden vs clean": "own clean", "hidden vs HCC": "HCC", "hidden vs MCC": "MCC"}
body = []
for x in R3.itertuples():
    ref = f"{x.b:.3f}" if "clean" in x.test else f"{x.b:.2f}"
    pa = "$<$0.001" if x.p_adj < 0.001 else f"{x.p_adj:.3f}"
    df = f"{x.diff:+.3f} [{x.lo:+.3f}, {x.hi:+.3f}]".replace("-", "$-$")
    body.append(f"\t\t{x.player} & {lab[x.test]} ({ref}) & {x.a:.3f} & {df} & {pa} & {x.outcome} \\\\")
tex_write("tab_rq3.tex", r"""
\begin{table}[ht]
	\centering
	\caption{Hidden-paddle results. Differences are hidden minus the comparison group, with 95\% bootstrap intervals; $p$-values are adjusted across the six tests.}
	\label{tab:rq3}
	\small
	\begin{tabular}{llcccl}
		\toprule
		Player & Compared with & Hidden & Difference & $p_{\mathrm{adj}}$ & Outcome \\
		\midrule
""" + "\n".join(body) + r"""
		\bottomrule
	\end{tabular}
\end{table}""")

# ------------------------------------------------------------------ ball-only control
BO = pd.read_csv(os.path.join(RES, "checks", "ball_only_control_v2.csv"))
BO = pd.concat([BO, pd.read_csv(os.path.join(RES, "random_floor_check.csv")).assign(policy="random")[["policy", "seed", "later"]]])
rg = np.random.default_rng(0); N["ball_only"] = {}
for k in ["random", "always0", "always1", "always2", "ruleA", "ruleB"]:
    v = BO[BO.policy == k].sort_values("seed").later.values; b = v[rg.integers(0, len(v), (20000, len(v)))].mean(1)
    N["ball_only"][k] = dict(n=int(len(v)), mean=r(v.mean()), ci=[r(np.percentile(b, 2.5), 2), r(np.percentile(b, 97.5), 2)])

# ------------------------------------------------------------------ process check
sp = pd.read_csv(os.path.join(RES, "checks", "step1_single_process_rerun.csv")).query("player=='DynaQ'").set_index("seed").later
pp = clean["DynaQ"].set_index("seed").later
J = pd.concat([sp.rename("single"), pp.rename("per")], axis=1).dropna()
N["process_gap"] = dict(process_diff=r(J.single.mean() - J.per.mean(), 2), dynaq_minus_hcc=r(J.per.mean() - cvals["HCC"].mean(), 2))
N["process_check"] = dict(n=int(len(J)), per=r(J.per.mean()), single=r(J.single.mean()), identical=int((J.per == J.single).sum()), within_0001=int((abs(J.per - J.single) < 1e-3).sum()),
                        closest=r(abs(J.per - J.single).min(), 4))

# ------------------------------------------------------------------ fixed-rule earlier rerun (unseeded)
fr = pd.read_csv(os.path.join(RES, "checks", "fixed_rule_rerun_local.csv"))
N["fixed_rerun_2026_11_11"] = {c: r(g.later.mean()) for c, g in fr.groupby("condition")}

# ------------------------------------------------------------------ reruns (Appendix B)
SAV = pd.concat([D[p][["player", "condition", "seed", "early", "later"]] for p in PLAYERS])
CK = os.path.join(RES, "checks")
def boot_diff(a, b, seed=0):
    g = np.random.default_rng(seed)
    d = a[g.integers(0, len(a), (20000, len(a)))].mean(1) - b[g.integers(0, len(b), (20000, len(b)))].mean(1)
    return [r(np.percentile(d, 2.5)), r(np.percentile(d, 97.5))]
A_ls = pd.read_csv(os.path.join(CK, "rerun_setA_learning_sample.csv"))
B_all = pd.read_csv(os.path.join(CK, "rerun_setB.csv"))
B_ls = B_all[B_all.tag == "learning_sample"]
ls = pd.concat([A_ls[["player", "condition", "seed", "early", "later"]], B_ls[["player", "condition", "seed", "early", "later"]]])
m = ls.merge(SAV, on=["player", "condition", "seed"], suffixes=("_new", "_saved"))
assert len(m) == len(ls)
N["rerun_learning"] = dict(games=int(len(m)), identical=int(((m.early_new == m.early_saved) & (m.later_new == m.later_saved)).sum()),
                           conditions=int(m[["player", "condition"]].drop_duplicates().shape[0]))
# unseeded fixed rule / random: compare reruns with the saved main results (same seeds)
N["rerun_unseeded"] = {}
fixed_saved = clean["Heuristic"].sort_values("seed")
for p, saved in [("Heuristic", fixed_saved.later.values), ("Random", RAND)]:
    runs = [B_all[(B_all.tag == "unseeded_rerun") & (B_all.player == p)].sort_values("seed").later.values]
    if p == "Random":
        runs.append(pd.read_csv(os.path.join(CK, "rerun_setA_random_unseeded.csv")).sort_values("seed").later.values)
    else:
        fr2 = pd.read_csv(os.path.join(CK, "fixed_rule_rerun_local.csv")); fr2 = fr2[fr2.condition == "clean"].sort_values("seed")
        runs.append(fr2.later.values)
    N["rerun_unseeded"][p] = dict(saved=r(saved.mean()), reruns=[r(x.mean()) for x in runs],
                                  diffs=[r(x.mean() - saved.mean()) for x in runs], diff_ci=[boot_diff(x, saved) for x in runs],
                                  identical_seeds=[int((x == saved).sum()) for x in runs], n=[int(len(x)) for x in runs])
    if p == "Heuristic":
        N["rerun_unseeded"][p]["reruns_vs_HCC_lo"] = [r(np.percentile(x[np.random.default_rng(0).integers(0, len(x), (20000, len(x)))].mean(1) - cb0["HCC"], 2.5)) for x in runs]
# fixed rule at 77% and 95% from the 11 Nov rerun
fr = pd.read_csv(os.path.join(CK, "fixed_rule_rerun_local.csv"))
N["fixed_rerun_11nov"] = {c: dict(rerun=r(g.later.mean()), saved=r(D["Heuristic"][D["Heuristic"].condition == c].later.mean()), n=int(len(g)))
                          for c, g in fr.groupby("condition")}
# seeded: exact reproducibility (two runs) and how far seeded results sit from the main results
A_sd = pd.read_csv(os.path.join(CK, "rerun_setA_seeded.csv"))
N["rerun_seeded"] = {}
for (p, c), g in A_sd.groupby(["player", "condition"]):
    a = g[g.repeat == 1].sort_values("seed"); b = g[g.repeat == 2].sort_values("seed")
    main = (RAND if p == "Random" else D[p][D[p].condition == c].sort_values("seed").later.values)[: len(a)]
    N["rerun_seeded"][f"A_{p}_{c}"] = dict(seeds=int(len(a)), identical=int(((a.early.values == b.early.values) & (a.later.values == b.later.values)).sum()),
                                           seeded_mean=r(a.later.mean()), main_mean_same_seeds=r(main.mean()), diff_ci=boot_diff(a.later.values, main))
for p in ["Heuristic", "Random"]:
    a = B_all[(B_all.tag == "seeded_A") & (B_all.player == p)].sort_values("seed"); b = B_all[(B_all.tag == "seeded_B") & (B_all.player == p)].sort_values("seed")
    sA = A_sd[(A_sd.player == p) & (A_sd.condition == "clean") & (A_sd.repeat == 1)].sort_values("seed").head(len(a))
    N["rerun_seeded"][f"B_{p}_clean"] = dict(seeds=int(len(a)), identical=int(((a.early.values == b.early.values) & (a.later.values == b.later.values)).sum()),
                                             same_as_setA=int((a.later.values == sA.later.values).sum()), seeded_mean=r(a.later.mean()))
# does any conclusion change? fixed rule / random against HCC in every rerun
N["rerun_conclusions"] = dict(
    fixed_clean_all_reruns_above_HCC=all(x > 0 for x in N["rerun_unseeded"]["Heuristic"]["reruns_vs_HCC_lo"]),
    random_reruns=N["rerun_unseeded"]["Random"]["reruns"])
U = N["rerun_unseeded"]; S = N["rerun_seeded"]
rows = [f"\t\tDynaQ and DynaQ-replay: {N['rerun_learning']['games']} games from {N['rerun_learning']['conditions']} conditions across all stages, incl.\\ hidden paddle & replayed vs.\\ saved & {N['rerun_learning']['identical']} of {N['rerun_learning']['games']} identical \\\\"]
for k, nm in enumerate(["rerun 1", "earlier rerun of 11 Nov."]):
    rows.append(f"\t\tFixed rule, clean, {U['Heuristic']['n'][k]} seeds, authors' setup ({nm}) & rerun vs.\\ saved & {U['Heuristic']['reruns'][k]:.3f} vs.\\ {U['Heuristic']['saved']:.3f}; difference {U['Heuristic']['diffs'][k]:+.3f} [{U['Heuristic']['diff_ci'][k][0]:+.3f}, {U['Heuristic']['diff_ci'][k][1]:+.3f}]; {U['Heuristic']['identical_seeds'][k]} seeds identical \\\\")
for k, nm in enumerate(["rerun 1", "rerun 2"]):
    rows.append(f"\t\tRandom player, clean, {U['Random']['n'][k]} seeds, authors' setup ({nm}) & rerun vs.\\ saved & {U['Random']['reruns'][k]:.3f} vs.\\ {U['Random']['saved']:.3f}; difference {U['Random']['diffs'][k]:+.3f} [{U['Random']['diff_ci'][k][0]:+.3f}, {U['Random']['diff_ci'][k][1]:+.3f}]; {U['Random']['identical_seeds'][k]} seeds identical \\\\")
for key, nm in [("A_Heuristic_clean", "Fixed rule, clean"), ("A_Heuristic_eye77", "Fixed rule, 77\\% observation noise"), ("A_Random_clean", "Random player, clean")]:
    v = S[key]; rows.append(f"\t\t{nm}, {v['seeds']} seeds, NumPy generator seeded & run 1 vs.\\ run 2 & {v['identical']} of {v['seeds']} identical; seeded mean {v['seeded_mean']:.3f} (main run, same seeds: {v['main_mean_same_seeds']:.3f}) \\\\")
for key, nm in [("B_Heuristic_clean", "Fixed rule, clean"), ("B_Random_clean", "Random player, clean")]:
    v = S[key]; rows.append(f"\t\t{nm}, {v['seeds']} seeds, seeded, on a second fresh setup & run 1 vs.\\ run 2, and vs.\\ the seeded run above & {v['identical']} of {v['seeds']} identical; {v['same_as_setA']} of {v['seeds']} identical to the earlier seeded run \\\\")
tex_write("tab_reruns.tex", "\n".join(rows).replace("+-", "-"))

# ------------------------------------------------------------------ table: levels per player
def lr(p, k): a, b = N["level_ranges"][p][k]; return f"{N['levels'][p][k]} levels ({a}--{b}\\%)"
tex_write("tab_levels.tex", r"""
\begin{table}[ht]
	\centering
	\caption{Number of noise levels run for each player (100 seeds each).}
	\label{tab:levels}
	\begin{tabular}{lcccc}
		\toprule
		Player & Observation noise & Action noise & Other conditions & Games \\
		\midrule
		Fixed rule & """ + lr("Heuristic", "eye") + " & " + lr("Heuristic", "hand") + f" & clean & {N['games']['Heuristic']:,} \\\\" + r"""
		DynaQ & """ + lr("DynaQ", "eye") + " & " + lr("DynaQ", "hand") + f" & clean, relative, hidden & {N['games']['DynaQ']:,} \\\\" + r"""
		DynaQ-replay & """ + lr("DynaQ-replay", "eye") + " & " + lr("DynaQ-replay", "hand") + f" & clean, relative, hidden & {N['games']['DynaQ-replay']:,} \\\\" + r"""
		Random & -- & -- & clean & """ + f"{N['games']['Random']:,}" + r""" \\
		\midrule
		Total & """ + f"{sum(N['levels'][p]['eye'] for p in PLAYERS)} & {sum(N['levels'][p]['hand'] for p in PLAYERS)} & 8 & {N['games_total']:,}" + r""" \\
		\bottomrule
	\end{tabular}
\end{table}""")

# ================================================================== FIGURES
def save(name): plt.tight_layout(); plt.savefig(os.path.join(FIG, name), dpi=220); plt.close()

# week-2 levels, log scale
fig, axs = plt.subplots(1, 2, figsize=(10, 4), sharey=True)
for ax, kind in zip(axs, ["eye", "hand"]):
    ax.axhspan(N["HCC_ci"][0], N["HCC_ci"][1], color="#e4e3df", lw=0)
    ax.axhline(N["HCC_mean"], color="#333", lw=1.2, label=f"Human cultures {N['HCC_mean']:.2f}")
    ax.axhline(N["MCC_mean"], color="#333", lw=1, ls="--", label=f"Mouse cultures {N['MCC_mean']:.2f}")
    ax.axhline(N["random_mean"], color="#999", lw=1, ls=":", label=f"Random player {N['random_mean']:.2f}")
    for p in PLAYERS:
        cs = ["clean"] + [c for c in levels.STEP8[p] if c.startswith(kind)]
        xs = [0 if c == "clean" else int(c[len(kind):]) for c in cs]
        ys = [D[p][D[p].condition == c].later.mean() for c in cs]
        ax.plot(xs, ys, marker="o", ms=3.5, lw=2, color=COL[p], label=NAME[p])
    ax.set_yscale("log"); ax.set_title(("Observation" if kind == "eye" else "Action") + " noise", loc="left")
    ax.set_xlabel("noise level (%)"); ax.set_yticks([0.8, 1, 2, 4, 8, 12]); ax.set_yticklabels(["0.8", "1", "2", "4", "8", "12"])
axs[0].set_ylabel("later-window hits per rally (log scale)"); axs[0].legend(frameon=False, fontsize=7.5)
save("week2_noise_scores.png")

# full dose-response
fig, axs = plt.subplots(1, 2, figsize=(6.6, 3.2), sharey=True)
for a, k in zip(axs, ["eye", "hand"]):
    a.axhspan(N["HCC_ci"][0], N["HCC_ci"][1], color=COL["HCC"], alpha=.15, lw=0); a.axhline(.88, color=COL["HCC"], lw=1)
    a.axhline(N["random_mean"], color=COL["Random"], ls=":", lw=1)
    for p in PLAYERS:
        g = D[p][D[p].kind == k].groupby("x").later.mean(); g.loc[0] = clean[p].later.mean(); g = g.sort_index()
        a.plot(g.index, g.values, "-o", ms=2.5, lw=1.2, color=COL[p], label=NAME[p])
    a.set_yscale("log"); a.set_yticks([0.8, 1, 1.5, 2, 3, 5, 8, 12]); a.set_yticklabels(["0.8", "1", "1.5", "2", "3", "5", "8", "12"])
    a.set_xlabel(f"{'observation' if k=='eye' else 'action'} noise (%)"); a.set_xlim(-2, 97)
axs[0].set_ylabel("hits per rally (log scale)"); axs[0].legend(frameon=False, fontsize=7.5)
save("dose_response_all.png")

# high-noise zones
fig, ax = plt.subplots(2, 3, figsize=(13, 7))
for j, p in enumerate(PLAYERS):
    for i, k in enumerate(["eye", "hand"]):
        a = ax[i, j]; g = LV[(LV.player == p) & (LV.noise == k) & (LV.level >= 30)]
        sig = (g.p_adj < 0.05) & (g.lo > 0)
        a.axhspan(N["HCC_ci"][0], N["HCC_ci"][1], color="#d9a441", alpha=.18, lw=0)
        a.axhline(0.88, color="#b07d1a", lw=1.2, label=f"Human cells {N['HCC_mean']:.2f} [{N['HCC_ci'][0]:.2f}, {N['HCC_ci'][1]:.2f}]")
        a.axhline(N["random_mean"], color="grey", ls=":", lw=1, label=f"Random play {N['random_mean']:.2f}")
        a.plot(g.level, g["mean"], "-", color="#2a78d6", lw=1)
        a.scatter(g.level[sig], g["mean"][sig], color="#2a78d6", s=18, zorder=3, label="significantly above human cells")
        a.scatter(g.level[~sig], g["mean"][~sig], facecolor="white", edgecolor="#2a78d6", s=22, zorder=3, label="not distinguishable")
        z = int(g.level[~sig].min()); a.axvspan(z, g.level.max() + 1, color="#2a78d6", alpha=.07, lw=0)
        a.set_title(f"{NAME[p]}: {'observation' if k=='eye' else 'action'} noise (zone from {z}%)", fontsize=10)
        a.set_xlabel(f"{'observation' if k=='eye' else 'action'} noise (%)"); a.set_ylabel("score (hits per rally)" if j == 0 else "")
h_, l_ = ax[0, 0].get_legend_handles_labels()
fig.legend(h_, l_, loc="lower center", ncol=4, frameon=False, fontsize=9)
plt.tight_layout(rect=(0, 0.05, 1, 1)); plt.savefig(os.path.join(FIG, "rq2_breaking_zones.png"), dpi=220); plt.close()

# outcome map
labc = {"A": 0, "?": 1, "=": 2}; cols = ["#2a78d6", "#d9d9d9", "#d9a441"]
fig, ax = plt.subplots(figsize=(6.6, 2.6)); y = 0; ylabs = []
for (p, k), g in LV.groupby(["player", "noise"], sort=False):
    for x in g.itertuples(): ax.add_patch(plt.Rectangle((x.level - .5, y - .4), 1, .8, color=cols[labc[x.lab]]))
    ylabs.append(f"{NAME[p]}: {'obs.' if k=='eye' else 'action'}"); y += 1
ax.set_xlim(0, 96); ax.set_ylim(-.6, y - .4); ax.set_yticks(range(y)); ax.set_yticklabels(ylabs); ax.invert_yaxis(); ax.set_xlabel("noise level (%)")
for c, l in zip(cols, ["significantly better than HCC", "inconclusive", "equivalent to HCC (±0.10)"]): ax.bar(0, 0, color=c, label=l)
ax.legend(frameon=False, fontsize=7, ncol=3, loc="upper center", bbox_to_anchor=(.5, 1.18))
save("outcome_map.png")

# breaking points
fig, ax = plt.subplots(figsize=(6.0, 2.8)); lab_ = []
for y, b in enumerate(BP):
    c = COL[b["player"]]; ax.plot([b["statistical"], b["mean_below"]], [y, y], color=c, lw=2, alpha=.5)
    ax.plot(b["statistical"], y, "o", color=c, mfc="white", ms=7); ax.plot(b["mean_below"], y, "s", color=c, ms=6)
    ax.text(b["mean_below"] + 1.2, y, f"{b['statistical']}% / {b['mean_below']}%", va="center", fontsize=7.5)
    lab_.append(f"{NAME[b['player']]}: {'observation' if b['noise']=='eye' else 'action'}")
ax.set_yticks(range(len(lab_))); ax.set_yticklabels(lab_); ax.invert_yaxis(); ax.set_xlim(30, 104); ax.set_xlabel("noise level (%)")
ax.plot([], [], "o", color="k", mfc="white", label="no longer significantly above HCC"); ax.plot([], [], "s", color="k", label="mean first below 0.88")
ax.legend(frameon=False, fontsize=7.5, loc="upper center", bbox_to_anchor=(0.45, -0.22), ncol=2)
save("breaking_points.png")

# clean distributions
fig, ax = plt.subplots(figsize=(6.4, 3.4)); rgj = np.random.default_rng(0)
groups = [("HCC sessions", cvals["HCC"], COL["HCC"]), ("MCC sessions", cvals["MCC"], COL["MCC"]), ("Random", RAND, COL["Random"]),
          ("DynaQ-replay", clean["DynaQ-replay"].later.values, COL["DynaQ-replay"]), ("DynaQ", clean["DynaQ"].later.values, COL["DynaQ"])]
for i, (n_, v, c) in enumerate(groups):
    ax.scatter(i + rgj.uniform(-.18, .18, len(v)), v, s=6, alpha=.45, color=c, lw=0)
    ax.boxplot(v, positions=[i], widths=.5, showfliers=False, medianprops=dict(color="k"), boxprops=dict(color=c), whiskerprops=dict(color=c), capprops=dict(color=c))
    ax.plot([i - .3, i + .3], [v.mean()] * 2, color="k", lw=1.6, ls="--")
ax.set_xticks(range(len(groups))); ax.set_xticklabels([g[0] for g in groups]); ax.set_ylabel("later-window hits per rally"); ax.set_ylim(0, 4.2)
ax.set_title("Clean play: one point per culture session or agent seed (dashed line = mean)", fontsize=9)
ax.text(4.45, 4.0, f"Fixed rule (not shown): mean {N['clean']['Heuristic']:.2f},\nrange {N['fixed_clean_min']:.1f}–{N['fixed_clean_max']:.1f}", ha="right", va="top", fontsize=7.5)
save("clean_distributions.png")

# process check
fig, ax = plt.subplots(figsize=(3.6, 3.4))
ax.scatter(J.per, J.single, s=10, color=COL["DynaQ"], alpha=.7); m = max(J.max()) + .1
ax.plot([0, m], [0, m], color="grey", lw=.8, ls=":"); ax.set_xlabel("one fresh process per seed"); ax.set_ylabel("all seeds in one process")
ax.set_title(f"DynaQ, clean, {len(J)} seeds\nmeans {J.per.mean():.3f} vs {J.single.mean():.3f}", fontsize=9)
save("process_check.png")

# noise-rate check
fig, axs = plt.subplots(1, 2, figsize=(6.2, 2.8))
for a, (k, c) in zip(axs, [("eye", "eye_rate"), ("hand", "hand_rate")]):
    for p in PLAYERS:
        g = D[p][D[p].kind == k].groupby("x")[c].mean() * 100; a.plot(g.index, g.values, "o", ms=3, color=COL[p], label=NAME[p])
    a.plot([0, 100], [0, 100], color="grey", lw=.8, ls=":"); a.set_xlabel("requested (%)"); a.set_ylabel("measured (%)")
    a.set_title("observation noise" if k == "eye" else "action noise", fontsize=9)
axs[0].legend(frameon=False, fontsize=7)
save("noise_rate_check.png")

# early vs later
fig, ax = plt.subplots(figsize=(6.4, 3.0)); xs = []
conds = [("DynaQ", "clean"), ("DynaQ", "eye40"), ("DynaQ", "hand30"), ("DynaQ-replay", "clean"), ("DynaQ-replay", "eye40"), ("DynaQ-replay", "hand30")]
N["early_later"] = {}
for i, (p, c) in enumerate(conds):
    g = D[p][D[p].condition == c]; e, l = g.early.mean(), g.later.mean()
    ax.plot([i - .15, i + .15], [e, l], "-o", color=COL[p]); xs.append(("DynaQ" if p == "DynaQ" else "DynaQ-\nreplay") + f"\n{c}")
    N["early_later"][f"{p}_{c}"] = [r(e), r(l)]
for pos, k in [(6, "HCC"), (7, "MCC")]:
    ax.plot([pos - .15, pos + .15], [N[k + "_early"], N[k + "_later"]], "-o", color=COL[k]); xs.append(f"{k}\ncultures")
ax.set_xticks(range(len(xs))); ax.set_xticklabels(xs, fontsize=7); ax.set_ylabel("hits per rally")
ax.set_title("Early (left point) vs later (right point) window", fontsize=9)
save("early_later.png")

# RQ3
fig, ax = plt.subplots(figsize=(6.4, 3.6)); rg3 = np.random.default_rng(0)
ax.axhspan(N["HCC_ci"][0], N["HCC_ci"][1], color="#d9a441", alpha=.18, lw=0); ax.axhline(0.88, color="#b07d1a", lw=1.2, label=f"Human cells (HCC) {N['HCC_mean']:.2f}")
ax.axhline(N["MCC_mean"], color="#555", ls="--", lw=1, label=f"Mouse cells (MCC) {N['MCC_mean']:.2f}")
ax.axhline(N["random_mean"], color="grey", ls=":", lw=1, label=f"Random play {N['random_mean']:.2f}")
for i, p in enumerate(["DynaQ", "DynaQ-replay"]):
    for j, (c, col, lb) in enumerate([("clean", "#2a78d6", "Paddle visible"), ("hidden", "#e0603a", "Paddle hidden")]):
        v = D[p][D[p].condition == c].later.values; b = ts.boot_agent(v, rg3); lo, hi = np.percentile(b, [2.5, 97.5])
        x = i + (j - 0.5) * 0.3
        ax.errorbar(x, v.mean(), yerr=[[v.mean() - lo], [hi - v.mean()]], fmt="o", color=col, capsize=4, ms=7, label=lb if i == 0 else None)
        ax.text(x + 0.05, v.mean(), f"{v.mean():.3f}", va="center", fontsize=8)
ax.set_xticks([0, 1]); ax.set_xticklabels(["DynaQ", "DynaQ-replay"]); ax.set_xlim(-.6, 1.6)
ax.set_ylabel("score (hits per rally, later window)"); ax.legend(fontsize=7, frameon=False, loc="upper right", ncol=2)
save("rq3_hidden_paddle.png")

# ball-only control
fig, ax = plt.subplots(figsize=(6.4, 3.0))
order = [("random", "Random"), ("always0", "Always 0\n(+10)"), ("always1", "Always 1\n(−10)"), ("always2", "Always 2\n(no push)"), ("ruleA", "Rule A"), ("ruleB", "Rule B")]
for i, (k, l) in enumerate(order):
    v = N["ball_only"][k]; ax.errorbar(i, v["mean"], yerr=[[v["mean"] - v["ci"][0]], [v["ci"][1] - v["mean"]]], fmt="o", color="#333", capsize=4)
    ax.text(i + .08, v["mean"], f"{v['mean']:.3f}", va="center", fontsize=8)
ax.axhspan(N["HCC_ci"][0], N["HCC_ci"][1], color=COL["HCC"], alpha=.15, lw=0); ax.axhline(.88, color=COL["HCC"], lw=1)
ax.axhline(N["clean"]["DynaQ"], color=COL["DynaQ"], ls="--", lw=1)
ax.text(-0.45, N["clean"]["DynaQ"] + .015, f"DynaQ clean {N['clean']['DynaQ']:.3f}", color=COL["DynaQ"], fontsize=7, ha="left", va="bottom")
ax.text(5.45, 0.86, "HCC 0.88", color=COL["HCC"], fontsize=7, ha="right", va="top")
ax.set_xticks(range(6)); ax.set_xticklabels([o[1] for o in order], fontsize=7.5); ax.set_ylabel("hits per rally"); ax.set_xlim(-.5, 5.6)
save("ball_only_control.png")

json.dump(N, open(os.path.join(OUT, "numbers.json"), "w"), indent=1, default=str)
print("wrote", len(os.listdir(FIG)), "figures,", len(os.listdir(TAB)), "tables and build/numbers.json")

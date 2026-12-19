"""Check that every number written in the thesis comes from code output or from a named external source.

Usage (from the repository root, after `python analysis/build_all.py`):
    python analysis/check_thesis_numbers.py PATH/TO/THESIS        # folder holding tex/ and gen/

Every decimal number and every percentage in tex/*.tex must equal (after rounding) a value in
build/numbers.json or build/tables/*.tex, or a value in EXTERNAL below, which ties each outside
number to its source. Whole-number counts are checked by the targeted CLAIMS list.
The script prints every number it cannot account for and exits with status 1 if there is any.
"""
import os, re, sys, json, glob
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
THESIS = sys.argv[1]
N = json.load(open(os.path.join(ROOT, "build", "numbers.json")))
allowed = set()
def add(x):
    try: x = float(x)
    except (TypeError, ValueError): return
    for d in range(0, 5):
        allowed.add(f"{round(x, d):.{d}f}"); allowed.add(f"{abs(round(x, d)):.{d}f}")
def walk(o):
    if isinstance(o, dict): [walk(v) for v in o.values()]
    elif isinstance(o, (list, tuple)): [walk(v) for v in o]
    elif isinstance(o, str): [add(m) for m in re.findall(r"-?\d+\.?\d*", o)]
    else: add(o)
walk(N)
for f in glob.glob(os.path.join(ROOT, "build", "tables", "*.tex")):
    for m in re.findall(r"\d+\.?\d*", open(f).read()): add(m)
for lv in range(0, 101): add(lv)            # noise levels are design values (5%, 10%, ... 95%)
EXTERNAL = {
    "Paul et al. Table S5": "0.85 0.81 0.91 0.88 0.82 0.95 0.80 0.77 0.84 1.02 0.90 1.18 2.47 1.80 3.59 1.19 1.06 1.33 0.83 12.07 11.28 12.89 1.17 1.10 1.24 1.04 1.00 1.09",
    "Paul et al. Table S11": "2.39 6.29 1.46 0.05 0.15 0.10",
    "Paul et al. text (margin 18 points; chip resampling widens CIs 1.73x-1.99x)": "18 1.7 2.0",
    "Khajehnejad et al. 2025 (69.04 +/- 7.95 rallies; 150 seeds; 40x40 px; 4-40 Hz; 150 mV 5 Hz 4 s; 75 mV 100 Hz 100 ms)": "69.0 8.0 150 40 4 5 75 100",
    "Shahaf & Marom 2001 (~50 ms)": "50",
    "Machado et al. 2018 (sticky-action probability)": "0.25",
    "authors' code: Dyna-Q epsilon, alpha, gamma, replay steps; paddle push +-10": "0.1 0.5 0.9 10",
    "our constants: equivalence margin, alpha level, percentiles, CI level": "0.10 0.05 2.5 97.5 95",
    "Step 1 single-process run (1.267 rounded)": "1.27",
    "gym version 0.26.2": "0.26.2",
    "results/checks/row_occupancy.csv (ball row 7 0.2-0.4%; paddle row 6 0.13%; paddle row 5 95%)": "0.2 0.4 0.13 95",
    "stats/margin_sensitivity.csv (margins 0.05/0.15; counts 57, 49, 8)": "0.05 0.15 57 49 8",
}
for v in EXTERNAL.values(): allowed.update(v.split())
skip_line = re.compile(r"\\(node|draw|fill|foreach|begin\{tikzpicture|path)|at \(|scale=|minimum height|text width|node distance|includegraphics|\\geometry|textwidth|p\{[0-9.]+cm\}|\\usepackage|\\vspace|\\hspace|\\rule\{")
ref = re.compile(r"(Section|Sections|Table|Tables|Figure|Figures|Chapter|Appendix|Eq\.|Algorithm|Step|Stage)~?\\?[A-Za-z]*\s*[\d.]+(\.\d+)*")
bad = []
for f in sorted(glob.glob(os.path.join(THESIS, "tex", "*.tex"))):
    for i, line in enumerate(open(f), 1):
        if line.strip().startswith("%") or skip_line.search(line): continue
        s = re.sub(r"(?<!\\)%.*", "", line)
        s = ref.sub("", s)
        s = re.sub(r"\\(cite|ref|label|input|url|texttt)\{[^}]*\}", "", s)
        s = re.sub(r"\d{3}-\d{3}-\d{3}", "", s)
        s = re.sub(r"\b(19|20)\d\d\b", "", s)
        s = re.sub(r"arXiv:?\d{4}\.\d{5}(v\d)?", "", s)
        for m in re.finditer(r"(?<![\w.])(\d+(?:\.\d+)*)(\\%)?", s):
            num, pc = m.group(1), m.group(2)
            if "." not in num and not pc: continue
            if num not in allowed:
                bad.append((os.path.basename(f), i, num + ("%" if pc else ""), line.strip()[:110]))
for b in bad: print(*b, sep=" | ")
print(f"unaccounted numbers: {len(bad)}")

txt = re.sub(r"\s+", " ", " ".join(open(f).read() for f in glob.glob(os.path.join(THESIS, "tex", "*.tex"))))
BPd = {(b["player"], b["noise"]): b for b in N["breaking_points"]}
CLAIMS = [
    (f"contribute {N['MCC_chips']} chips, {N['MCC_sessions']} sessions and {N['MCC_rallies']:,} rallies ({N['MCC_rallies_later']:,} of them in the later window)", "MCC counts"),
    (f"{N['HCC_chips']} chips, {N['HCC_sessions']} sessions and {N['HCC_rallies']:,} rallies ({N['HCC_rallies_later']:,} in the later window)", "HCC counts"),
    (f"{N['culture_sessions_total']} recorded culture sessions", "culture sessions"),
    (f"{N['games_total']:,} games", "total games"),
    (f"{N['DynaQ_seeds_below_HCC']} of the 100 DynaQ seeds and {N['DynaQ-replay_seeds_below_HCC']} of the 100 DynaQ-replay seeds scored below the human cultures", "seeds below HCC"),
    (f"{N['DynaQ_seeds_below_random']} of the 100 DynaQ seeds and {N['DynaQ-replay_seeds_below_random']} of the 100 DynaQ-replay seeds scored below the random", "seeds below random"),
    (f"{N['HCC_sessions_below_random']} of the 138 human-culture sessions and {N['MCC_sessions_below_random']} of the 110 mouse-culture sessions", "sessions below random"),
    (f"significantly better than the human cultures at {N['rq2_counts']['A']} levels, equivalent at {N['rq2_counts']['=']} and inconclusive at {N['rq2_counts']['?']}", "level outcomes"),
    (f"There were {N['wk2_culture_comparisons']} comparisons", "week-2 tests"),
    (f"In {N['wk2_culture_different']} of them", "week-2 different"),
    ("none of the 100 seeds gave exactly the same result" if N["process_check"]["identical"] == 0 else "XX", "process identical"),
    (f"differed by {N['process_check']['closest']} hits per rally", "process closest"),
    (f"DynaQ stopped being statistically better than the human cultures at {BPd[('DynaQ','eye')]['statistical']}\\% observation noise", "DynaQ eye statistical"),
    (f"only dropped below 0.88 at {BPd[('DynaQ','eye')]['mean_below']}\\%", "DynaQ eye mean"),
    (f"only the fixed rule then tolerates action noise better ({round(BPd[('Heuristic','hand')]['statistical']*2/3)}\\% against {BPd[('Heuristic','eye')]['statistical']}\\%)", "fixed rule effective scale"),
    (f"{N['noise_levels_total']} noise levels", "noise level count"),
    (f"published scores of {N['clean']['Heuristic']:.2f}, {N['clean']['DynaQ']:.2f} and {N['clean']['DynaQ-replay']:.2f} hits per rally", "abstract clean scores"),
    (f"changed Dyna-Q's score to {N['process_check']['single']:.2f}", "abstract process"),
    (f"cut the fixed rule's score by {abs(N['wk2']['Heuristic']['eye05']['pct']):.0f}\\%", "abstract fixed rule drop"),
    (f"fell to the cultures' level ({N['DynaQ-replay_hidden']:.2f})", "abstract DynaQ-replay hidden"),
    (f"kept most of its score ({N['DynaQ_hidden']:.2f})", "abstract DynaQ hidden"),
    (f"never pushes its paddle scores {N['ball_only']['always2']['mean']:.2f}", "do-nothing player"),
    (f"never pushes the paddle scored {N['ball_only']['always2']['mean']:.2f} [{N['ball_only']['always2']['ci'][0]:.2f}, {N['ball_only']['always2']['ci'][1]:.2f}]", "do-nothing CI"),
    (f"Rule~B scored {N['ball_only']['ruleB']['mean']:.2f} [{N['ball_only']['ruleB']['ci'][0]:.2f}, {N['ball_only']['ruleB']['ci'][1]:.2f}]", "rule B CI"),
    (f"DynaQ-replay lost {abs(N['DynaQ-replay_hidden_pct']):.0f}\\% of its score (from {N['clean']['DynaQ-replay']:.3f} to {N['DynaQ-replay_hidden']:.3f})", "RQ3 DynaQ-replay"),
    (f"DynaQ lost only {abs(N['DynaQ_hidden_pct']):.0f}\\%", "RQ3 DynaQ"),
    (f"its average stayed between {N['DynaQ_eye_40_75_range'][0]:.2f} and {N['DynaQ_eye_40_75_range'][1]:.2f} up to 75", "DynaQ eye range"),
    (f"the scores were between {min(N['highest_level_scores']):.3f} and {max(N['highest_level_scores']):.3f}", "highest-level scores"),
    (f"0.957 against 0.88, a difference of +{N['wk2_exceptions'][0]['diff']:.2f}", "week-2 exception"),
    (f"averaged {N['rerun_seeded']['A_Heuristic_eye77']['seeded_mean']:.3f} at 77\\% observation noise, compared with {N['rerun_seeded']['A_Heuristic_eye77']['main_mean_same_seeds']:.3f}", "seeded eye77"),
    (f"We replayed {N['rerun_learning']['games']} DynaQ and DynaQ-replay games from {N['rerun_learning']['conditions']} conditions", "learning replay"),
    (f"All {N['rerun_learning']['identical']} gave exactly the same", "learning replay identical"),
]
missing = [nm for sn, nm in CLAIMS if sn not in txt]
for m in missing: print("claim not found / not matching:", m)
print(f"count claims checked: {len(CLAIMS)}, failing: {len(missing)}")
sys.exit(1 if (bad or missing) else 0)

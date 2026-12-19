"""Step-wise noise search: raise the noise 1% at a time until the agent's mean score
falls below the culture threshold. Every level uses run_plan (100 seeds, saved after each seed,
resumable), so a stopped search simply continues where it left off."""
import os, csv
import noise_lib as nl

HCC, MCC = 0.880, 0.847          # culture means (OSF data, chip 7282 excluded; Paul et al. Table S3)


def level_name(kind, pct):
    return f"{kind}{pct:02d}"     # eye05, eye17, hand100 ...


def level_mean(out_csv, player, cond, seeds):
    if not os.path.exists(out_csv):
        return None, 0
    vals = [float(r["later"]) for r in csv.DictReader(open(out_csv))
            if r["player"] == player and r["condition"] == cond and int(r["seed"]) < seeds]
    return (sum(vals) / len(vals) if vals else None), len(vals)


def search(player, kind, out_csv, start=1, stop_below=MCC, seeds=100, workers=2, max_pct=100, confirm=2):
    """kind = 'eye' (observation noise) or 'hand' (action noise).
    Stops after `confirm` consecutive levels below `stop_below`, so one unlucky level cannot end the search.
    NOTE: the searches actually run for the thesis (Steps 10 and 11) did NOT use this function; they used a
    simpler jump() that stops at the first level whose mean is below 0.88 (see archive/ notebooks)."""
    key = "eye_noise" if kind == "eye" else "hand_noise"
    crossed_hcc = None
    below_run = 0
    for pct in range(start, max_pct + 1):
        name = level_name(kind, pct)
        nl.CONDITIONS[name] = {key: pct / 100}
        m, n = level_mean(out_csv, player, name, seeds)
        if n < seeds:
            nl.run_plan(player, out_csv, seeds=seeds, conditions=[name], workers=workers)
            m, n = level_mean(out_csv, player, name, seeds)
        print(f"{player} {kind} {pct:3d}% -> mean {m:.3f}  (HCC {HCC}, MCC {MCC})", flush=True)
        if crossed_hcc is None and m < HCC:
            crossed_hcc = pct
            print(f"  >> first level below HCC: {pct}%", flush=True)
        below_run = below_run + 1 if m < stop_below else 0
        if below_run >= confirm:
            first = pct - confirm + 1
            print(f"  >> below MCC from {first}% ({confirm} levels in a row) -- search stops here", flush=True)
            return dict(player=player, kind=kind, below_hcc=crossed_hcc, below_mcc=first)
    return dict(player=player, kind=kind, below_hcc=crossed_hcc, below_mcc=None)

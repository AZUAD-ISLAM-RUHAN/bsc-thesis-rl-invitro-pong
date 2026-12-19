"""Every condition in results/*.csv, as a fixed list.

STEP8 holds the first noise experiment (week 2). THRESHOLD holds the higher-noise
levels added in week 3. Running these lists re-creates exactly the set of conditions
we report, with no adaptive search. Generated from results/*.csv on 11 Nov 2026."""

STEP8 = {
    "Heuristic": ['clean', 'eye05', 'eye10', 'eye15', 'eye25', 'eye40', 'hand05', 'hand10', 'hand20', 'hand30'],
    "DynaQ": ['clean', 'eye05', 'eye10', 'eye15', 'eye25', 'eye40', 'hand05', 'hand10', 'hand20', 'hand30', 'relative'],
    "DynaQ-replay": ['clean', 'eye05', 'eye10', 'eye15', 'eye25', 'eye40', 'hand05', 'hand10', 'hand20', 'hand30', 'relative'],
}

THRESHOLD = {
    "Heuristic": ['eye41', 'eye42', 'eye43', 'eye44', 'eye45', 'eye46', 'eye47', 'eye48', 'eye49', 'eye50', 'eye51', 'eye52', 'eye53', 'eye54', 'eye55', 'eye56', 'eye57', 'eye58', 'eye59', 'eye60', 'eye61', 'eye62', 'eye63', 'eye64', 'eye65', 'eye66', 'eye67', 'eye72', 'eye77', 'hand35', 'hand40', 'hand45', 'hand50', 'hand55', 'hand60', 'hand65', 'hand70', 'hand75', 'hand80', 'hand85', 'hand90', 'hand95'],
    "DynaQ": ['eye45', 'eye50', 'eye55', 'eye60', 'eye65', 'eye70', 'eye75', 'eye80', 'hand35', 'hand40', 'hand45', 'hand50', 'hand55', 'hand60', 'hand65', 'hand70', 'hand75', 'hand80'],
    "DynaQ-replay": ['eye45', 'eye50', 'eye55', 'eye60', 'eye65', 'eye70', 'eye75', 'hand35', 'hand40', 'hand45', 'hand50', 'hand55', 'hand60', 'hand65', 'hand70'],
}

REFINE = {
    "Heuristic": ["eye73", "eye74", "hand91", "hand92", "hand93"],
    "DynaQ": ["eye76", "hand76", "hand77", "hand78", "hand79"],
    "DynaQ-replay": ["eye71", "eye72", "eye73", "eye74", "hand66", "hand67", "hand68", "hand69"],
}   # RQ2 (Step 11): the 1% levels actually run inside each 5% window where the mean first fell below 0.88, stopping at the first level below 0.88

HIDDEN = {
    "DynaQ": ["hidden"],
    "DynaQ-replay": ["hidden"],
}   # proposal RQ3: ball visible, paddle hidden (the fixed rule needs the paddle, so it is not run)

def noise_of(name):
    """Condition name -> keyword arguments for noise_lib (eye41 -> eye_noise=0.41)."""
    if name == "clean": return {}
    if name == "relative": return {"relative": True}
    if name == "hidden": return {"hide_paddle": True}
    import re
    m = re.match(r"(eye|hand)(\d+)$", name)
    if not m: raise ValueError(name)
    return {("eye_noise" if m.group(1) == "eye" else "hand_noise"): int(m.group(2)) / 100}

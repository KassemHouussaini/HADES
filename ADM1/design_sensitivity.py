"""
design_sensitivity.py
=====================
Design sensitivity run around the optimal designs (decision log F37; planned
in F13 and the F32 amendment).

main_v4/main_v5 hold three design choices fixed (sweep_engine.MAIN_V4_FIXED_DESIGN
and MAIN_V4_W_LEVELS):
    HTC water content           0.85   (both pathways)
    process-water dilution      25 kg COD/m3 (Pathway A digester feed)
    B digester feed solids      0.10   (Pathway B)
    A digester retention time   30 d   (Pathway A, F26; B chooses 30 / 40 / 50 d)
Each is varied here one at a time, the others at their main-run value, at
each waste's optimal design, on the same 100 samples (same point dicts as the
main run, so every sampled input is identical):
    HTC water      0.80 / 0.90        A and B   (F32 amendment: 80 / 85 / 90 %)
    COD target     15 / 50 kg/m3 and undiluted   A only   (F32: 15 / 25 / 50 and undiluted)
    B solids       0.06 / 0.08 / 0.12  B only   (F32: 6 / 8 / 10 / 12 %)
    A retention    40 / 50 d           A only   (F37 amendment: B takes 50 d in
                   almost every cell while A was fixed at 30 d; this tests whether
                   that asymmetry favours B. 15 d washes A's methanogens out, F26,
                   so only longer times are tested)
"Undiluted": translate_pw_to_adm1 dilutes only when the raw process-water COD
is above COD_conc_target (ADM1.py, dilution block), so a target far above any
process-water COD (UNDILUTED, kg COD/m3) leaves the process water as produced.
A waste wetter than the HTC water level runs at its own moisture (no
pressing, F32): the 0.80 level only changes the drier samples.

Optimal designs (SENS_DESIGN): the climate change optimum of main_v5 that is
most frequent for each waste over its 33 cells (results/sweeps/main_v5/
fair_best_vs_best_GWP100.csv): A at 180 C / 60 min for food waste, OFMSW and
sewage sludge (32, 32 and 33 cells), 180 C / 240 min for dairy manure (23 of
33); B at 180 C / 60 min / 50 d for all (32 to 33 of 33). Every cell is
compared at these designs, including the few whose own optimum differs, so
that base and variants are compared at the same design (stated in the
results).

Comparison (compare): per cell (waste x province x heat supply) and impact,
share of samples where A has the lower impact, as in step 13:
    base          A base   vs B base     (main-run points)
    HTC water w   A at w   vs B at w     (the water rule applies to both plants)
    COD c         A at c   vs B base
    B solids s    A base   vs B at s
    A retention h A at h   vs B base     (B at its own optimum, mostly 50 d)
robust A >= 0.8, robust B <= 0.2, otherwise uncertain (step 13).
"""
import copy

import numpy as np
import pandas as pd

BASE_LEVELS = {"target_moisture_HTC": 0.85, "COD_target": 25.0, "TS_target": 0.10,   # MAIN_V4 (F13, F32)
               "HRT": 30.0}                     # Pathway A digester, d (F26); only checked for A points

UNDILUTED = 1.0e9   # kg COD/m3: above any process-water COD, so no dilution (module docstring)

# (lever name, point key, levels other than the base, pathways it applies to)
LEVERS = [
    ("W", "target_moisture_HTC", [0.80, 0.90], "AB"),
    ("COD", "COD_target", [15.0, 50.0, UNDILUTED], "A"),
    ("TS", "TS_target", [0.06, 0.08, 0.12], "B"),
    ("HRT_A", "HRT", [40.0, 50.0], "A"),        # F37 amendment
]

# per waste: A (T, RT) and B (T, RT, HRT), most frequent main_v5 climate change optimum (docstring)
SENS_DESIGN = {
    "food_waste":    {"A": (180, 60), "B": (180, 60, 50.0)},
    "ofmsw":         {"A": (180, 60), "B": (180, 60, 50.0)},
    "sewage_sludge": {"A": (180, 60), "B": (180, 60, 50.0)},
    "dairy_manure":  {"A": (180, 240), "B": (180, 60, 50.0)},
}

CELLK = ["feedstock", "context", "heat_config"]


def level_label(lever, level):
    """Short text for a lever level, used in point ids and tables."""
    if lever == "COD" and level >= UNDILUTED:
        return "undiluted"
    if lever in ("W", "TS"):
        return f"{round(100 * level):d}%"
    if lever == "HRT_A":
        return f"{level:g} d"
    return f"{level:g}"


def _is_base(p, design):
    d = design.get(p["feedstock_label"] if "feedstock_label" in p else p["feedstock_type"])
    if d is None:
        return False
    if abs(float(p.get("target_moisture_HTC", 0.85)) - BASE_LEVELS["target_moisture_HTC"]) > 1e-9:
        return False
    if p["pathway"] == "A":
        return (p["T"], p["RT"]) == d["A"]
    T, RT, H = d["B"]
    return (p["T"], p["RT"]) == (T, RT) and abs(float(p.get("HRT", 30)) - H) < 1e-9


def make_points(points, design=SENS_DESIGN, levers=LEVERS):
    """Sensitivity points from the main-run point dicts (step 2): each base
    point at the optimal design, copied once per lever level that applies to
    its pathway, with that one key changed. The sampled inputs (params, feed,
    x) are those of the main run. Point ids: main id + "__<lever><label>"."""
    out = []
    for p in points:
        if not _is_base(p, design):
            continue
        for lever, key, levels, pws in levers:
            if p["pathway"] not in pws:
                continue
            if key != "target_moisture_HTC" and p.get(key) != BASE_LEVELS[key]:
                raise ValueError(f"{p['point_id']}: {key} = {p.get(key)}, expected the main-run value "
                                 f"{BASE_LEVELS[key]}")
            for lv in levels:
                q = copy.deepcopy(p)
                q[key] = float(lv)
                q["x"] = {**p.get("x", {}), "sens_lever": lever, "sens_level": float(lv)}
                tag = level_label(lever, lv).replace("%", "").replace(" ", "")
                q["point_id"] = f"{p['point_id']}__{lever}{tag}"
                out.append(q)
    return out


def robust(s):
    return "robust A" if s >= 0.8 else ("robust B" if s <= 0.2 else "uncertain")


def _base_rows(D, design):
    """Main-run rows at the optimal designs, per pathway."""
    keep = []
    for fl, d in design.items():
        x = D[D["feedstock"] == fl]
        w = np.isclose(x["W"].astype(float), BASE_LEVELS["target_moisture_HTC"])
        a = x[(x["pathway"] == "A") & (x["T"] == d["A"][0]) & (x["RT"] == d["A"][1]) & w]
        T, RT, H = d["B"]
        b = x[(x["pathway"] == "B") & (x["T"] == T) & (x["RT"] == RT) & np.isclose(x["HRT"].astype(float), H) & w]
        keep += [a, b]
    return pd.concat(keep, ignore_index=True)


def _share(a, b, lab):
    w = a[CELLK + ["sample_id", lab]].rename(columns={lab: "A"}).merge(
        b[CELLK + ["sample_id", lab]].rename(columns={lab: "B"}), on=CELLK + ["sample_id"])
    w = w.dropna(subset=["A", "B"])
    g = w.assign(A_better=w["A"] < w["B"], d=w["A"] - w["B"]).groupby(CELLK)
    return g.agg(share_A_wins=("A_better", "mean"), n=("A_better", "size"), median_A_minus_B=("d", "median"))


def compare(D_main, D_sens, methods, design=SENS_DESIGN, levers=LEVERS):
    """Long table: cell x method x (lever, level) with the share of samples
    where A wins, its verdict, the base share and verdict (main run at the
    same designs) and whether the verdict changed. D_main and D_sens must be
    corrected the same way (displaced heat at the limits, step 9)."""
    base = _base_rows(D_main, design)
    bA, bB = base[base["pathway"] == "A"], base[base["pathway"] == "B"]
    lev = D_sens["x_sens_lever"]
    val = D_sens["x_sens_level"].astype(float)
    rows = []
    for lab in methods:
        rows.append(_share(bA, bB, lab).assign(method=lab, lever="base", level=""))
        for lever, key, levels, pws in levers:
            for lv in levels:
                s = D_sens[(lev == lever) & np.isclose(val, lv)]
                a = s[s["pathway"] == "A"] if "A" in pws else bA     # lever not applied: main-run base
                b = s[s["pathway"] == "B"] if "B" in pws else bB
                rows.append(_share(a, b, lab).assign(method=lab, lever=lever, level=level_label(lever, lv)))
    res = pd.concat(rows).reset_index()
    res["verdict"] = res["share_A_wins"].map(robust)
    b = res[res["lever"] == "base"].set_index(CELLK + ["method"])[["share_A_wins", "verdict"]]
    res = res.join(b.rename(columns={"share_A_wins": "base_share", "verdict": "base_verdict"}), on=CELLK + ["method"])
    res["changed"] = res["verdict"] != res["base_verdict"]
    return res


def summary(res):
    """Per method, lever and level: cells compared, verdict changes (and to
    which verdict), median and largest change of the share, in points."""
    r = res[res["lever"] != "base"].copy()
    r["shift_pts"] = 100 * (r["share_A_wins"] - r["base_share"])
    g = r.groupby(["method", "lever", "level"], sort=False)
    out = g.agg(cells=("changed", "size"), verdict_changes=("changed", "sum"),
                median_shift_pts=("shift_pts", "median"),
                max_abs_shift_pts=("shift_pts", lambda s: s.abs().max()),
                min_n=("n", "min"))
    for v in ("robust A", "uncertain", "robust B"):
        out[f"to {v}"] = g.apply(lambda x, v=v: int((x["changed"] & (x["verdict"] == v)).sum()))
    return out.reset_index()


def stability(D_sens, D_main, design=SENS_DESIGN):
    """Digester state per waste, pathway, lever and level (one row per
    point, since process results do not depend on province or heat supply):
    pH, total ammonia and free ammonia (g N/L), failed evaluations."""
    def pts(D, lever, level):
        one = D.drop_duplicates("point_id")
        return one.assign(lever=lever, level=level)
    base = _base_rows(D_main, design)
    frames = [pts(base, "base", "")]
    for (lv_name, lv_val), x in D_sens.groupby(["x_sens_lever", "x_sens_level"]):
        frames.append(pts(x, lv_name, level_label(lv_name, float(lv_val))))
    d = pd.concat(frames, ignore_index=True)
    agg = {"_pH": ["min", "median"], "_TAN_gN_L": ["median", "max"], "_NH3_free_gN_L": ["median", "max"]}
    agg = {k: v for k, v in agg.items() if k in d}
    t = d.groupby(["feedstock", "pathway", "lever", "level"], sort=False).agg(agg)
    t.columns = [f"{a} {b}" for a, b in t.columns]
    return t.round(2)

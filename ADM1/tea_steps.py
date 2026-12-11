"""
Cost as a fourth objective in steps 13, 13b and 14 (techno-economic layer,
decision log F46, F50).

Input: the sweep results table D used by steps 13 and 13b (one row per point x
context x heat configuration, with the impact columns). The module adds the
cost per FU (techno_economics.cost_per_FU) for one capacity scenario, with the
cost draws paired to the process samples by sample_id, then:

  step 13b: design_choice.pareto_designs over the impacts + cost; design per
            pathway and cell chosen by a weighted sum of the relative scores,
            "w0.2", "w0.5", "w0.8" = weight on cost, the rest split equally
            over the impacts (main method, Kassem, log F53), or by minimax
            regret, "relative" (cost scaled by its gross cost, which stays
            positive) or "range" (checks);
  step 13:  share of samples where A is cheaper (and wins each impact) at the
            compromise designs; verdict robust A >= 0.8, robust B <= 0.2 (F31);
  step 14:  decision rules for the cost difference (driver_analysis.guide_rules)
            with the process factors and the cost draws as factors.

Nothing here changes the LCA: impacts are taken as given in D.
"""
import os
import glob

import numpy as np
import pandas as pd

import techno_economics as te
import design_choice as dc
import driver_analysis as da

COST = "Cost (CAD/t DM)"
GROSS = "gross_cost"
COST_FACTORS = ["c_" + k for k in te.COST_DIMS]


def add_cost(D, capacity, draws=None):
    """Copy of D with COST, GROSS, the cost-draw columns and 'missing'
    (components not computable from the row). capacity: 'small', 'medium',
    'large' (te.CAPACITY per feedstock). draws: te.cost_draws(...) or None for
    central values."""
    cost, gross, miss = [], [], []
    cols = {k: [] for k in COST_FACTORS}
    for r in D.to_dict("records"):
        cap = te.CAPACITY[r["feedstock"]][capacity]
        p = None if draws is None else draws[int(r["sample_id"])]
        o = te.cost_per_FU(r, r["context"], r["heat_config"], cap, p)
        cost.append(o["cost"])
        gross.append(o["gross_cost"])
        miss.append("; ".join(o["missing"]))
        for k in te.COST_DIMS:
            cols["c_" + k].append(np.nan if p is None else p[k])
    out = D.copy()
    out[COST], out[GROSS], out["missing"] = cost, gross, miss
    for k, v in cols.items():
        out[k] = v
    out["capacity"] = capacity
    return out


def cost_weights(method, impact_labs):
    """'w0.2' -> {COST: 0.2, each impact: 0.8 / n impacts} (log F53)."""
    wc = float(method[1:])
    if not 0.0 < wc < 1.0:
        raise ValueError(f"cost weight must be in (0, 1): {method}")
    return dict({l: (1.0 - wc) / len(impact_labs) for l in impact_labs}, **{COST: wc})


def step13b(Dc, impact_labs, regret="w0.5"):
    """Pareto set and chosen design per pathway and cell over impacts + cost.
    regret: "wX" (weighted sum, cost weight X), "relative" or "range"."""
    labs = list(impact_labs) + [COST]
    if regret.startswith("w"):
        P = dc.pareto_designs(Dc, labs, regret="weighted", scale={COST: GROSS},
                              weights=cost_weights(regret, impact_labs))
    else:
        scale = {COST: GROSS} if regret == "relative" else None
        P = dc.pareto_designs(Dc, labs, regret=regret, scale=scale)
    return P, dc.compromise(P)


def step13(Dc, chosen, impact_labs):
    """Share of A wins (A cheaper for cost) per cell at the chosen designs."""
    out = []
    for lab in list(impact_labs) + [COST]:
        # cells without a cost (missing price) get no cost verdict, not a false one
        D_ = Dc[Dc[lab].notna()] if lab == COST else Dc
        s = dc.share_at(D_, chosen, lab).reset_index()
        s["method"], s["verdict"] = lab, s["share_A_wins"].map(dc.robust)
        out.append(s)
    return pd.concat(out, ignore_index=True)


def step14_cost(Dc, chosen, factors=None, lo=0.2, hi=0.8):
    """Decision rules for A cheaper than B in the uncertain cells (share between
    lo and hi), at the chosen designs; factors: process x_* columns + cost draws."""
    cellk = dc.CELLK
    a = dc._at(Dc, chosen, "A", dc.DES["A"], cellk)
    b = dc._at(Dc, chosen, "B", dc.DES["B"], cellk)
    w = a.merge(b[cellk + ["sample_id", COST]], on=cellk + ["sample_id"], suffixes=("", "_B"))
    w = w.dropna(subset=[COST, COST + "_B"])
    w["A_better"] = w[COST] < w[COST + "_B"]
    f = factors or ([c for c in Dc.columns if c.startswith("x_")] + COST_FACTORS)
    rules, summ = [], []
    for key, g in w.groupby(cellk):
        s = g["A_better"].mean()
        if not (lo < s < hi):
            continue
        try:
            r, sm = da.guide_rules(g, f, min_leaf=20)
        except ValueError:
            continue
        rules.append(r.assign(**dict(zip(cellk, key))))
        summ.append(dict(zip(cellk, key), share_A_cheaper=s, **sm))
    return (pd.concat(rules, ignore_index=True) if rules else pd.DataFrame(),
            pd.DataFrame(summ))


def load_points(points_dir):
    """All rows of all point files (main_v5 smoke test; the notebook passes its
    own D with the corrections of steps 9 to 12)."""
    fs = sorted(glob.glob(os.path.join(points_dir, "s*.csv")))
    D = pd.concat((pd.read_csv(f) for f in fs), ignore_index=True)
    # main_v5 has 2 empty rows (only point_id filled) of 316,800: dropped
    return D.dropna(subset=["sample_id", "T"]).reset_index(drop=True)


def run(D, impact_labs, out_dir, capacities=("small", "medium", "large"),
        regret=("w0.2", "w0.5", "w0.8", "relative"),
        seed=20261211):
    """Steps 13b, 13 and 14 with cost, for each capacity and design-choice
    method (cost weights 0.2, 0.5, 0.8; relative regret as a check).
    Writes tea_compromise_*.csv, tea_share_*.csv, tea_rules_cost_*.csv."""
    os.makedirs(out_dir, exist_ok=True)
    draws = te.cost_draws(D["sample_id"].unique(), seed=seed)
    written = []
    for cap in capacities:
        Dc = add_cost(D, cap, draws)
        for rg in regret:
            P, C = step13b(Dc, impact_labs, rg)
            S = step13(Dc, C, impact_labs)
            R, RS = step14_cost(Dc, C)
            for name, df in (("compromise", C), ("share", S), ("rules_cost", R), ("rules_cost_summary", RS)):
                fn = os.path.join(out_dir, f"tea_{name}_{cap}_{rg}.csv")
                df.to_csv(fn, index=False)
                written.append(fn)
    return written

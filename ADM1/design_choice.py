"""
design_choice.py
================
One plant design per cell for all impact categories (decision log F35).

Step 13 of notebooks/main_sweep.ipynb first chose each pathway's best design
separately for each impact (F31): that is three different plants when the
impacts disagree. main_v4 showed they do: 130 of 132 A cells and all B cells
have more than one Pareto-optimal design over GWP, human health and ecosystem
quality. This module

  1. finds the Pareto set of designs per pathway and cell (mean impact over the
     uncertainty samples; the designer chooses before knowing them),
  2. picks one compromise design per pathway and cell by minimax relative
     regret: for each impact, how much worse (fraction of |best|) a design is
     than the best design for that impact; keep the design whose worst impact
     is least bad. Relative, not range-normalized: dividing by the range across
     designs makes a 4 % GWP spread weigh as much as a 30 % ecosystem spread.
     No weights between impacts are needed (ISO 14044:2006, 4.4.5: weighting
     shall not be used in comparative assertions disclosed to the public),
  3. compares A and B at the compromise designs (share of samples where A wins),
  4. checks how much the verdict depends on which Pareto design is chosen
     (minimum and maximum share of A wins over every Pareto A x Pareto B pair).

All inputs are the sweep results table (one row per point x context x heat
configuration) with columns pathway, sample_id, the cell keys, the design keys
and one column per impact (lower is better).
"""
import numpy as np
import pandas as pd

CELLK = ["feedstock", "context", "heat_config"]
DES = {"A": ["T", "RT", "W"], "B": ["T", "RT", "W", "HRT"]}


def robust(s):
    """Verdict from the share of samples where A wins (F31 thresholds)."""
    return "robust A" if s >= 0.8 else ("robust B" if s <= 0.2 else "uncertain")


def _rel_regret(v):
    """(n designs x n impacts) mean impacts -> worst relative regret per design.
    |best| floored at 1e-12 so an impact at exactly zero does not divide by zero;
    a best value near zero still inflates the regret (reported, not hidden)."""
    best = v.min(0)
    return ((v - best) / np.maximum(np.abs(best), 1e-12)).max(1)


def _range_regret(v):
    """(n designs x n objectives) -> worst range-normalised regret per design:
    (f - best) / (worst - best) per objective, 0 when all designs are equal.
    Defined for negative values (cost with revenues); used once cost is an
    objective (log F46, F50). Trade-off: a small spread weighs as much as a
    large one (the reason for relative regret in F35)."""
    best, worst = v.min(0), v.max(0)
    span = np.where(worst - best > 0, worst - best, 1.0)
    return ((v - best) / span).max(1)


def pareto_designs(D, labs, cellk=CELLK, des=DES, regret="relative", scale=None, weights=None):
    """Mean impact of every design per pathway and cell, with
    pareto (no other design is at least as good on every impact and better on
    one) and rel_regret (worst regret over the impacts).
    regret: "relative" (F35, fraction of |best|), "range" (best = 0, worst = 1)
    or "weighted" (log F53: weighted sum of the relative scores, weights =
    {lab: w}, renormalised over the objectives present in the cell; the
    score is stored in rel_regret so that compromise() picks its minimum; with
    all weights > 0 the minimum is a Pareto design).
    scale: optional {lab: column} whose mean replaces |best| as the denominator
    of the relative regret for that objective (cost: gross cost, which stays
    positive when the net cost crosses zero; log F50)."""
    rows = []
    for pw, dk in des.items():
        extra = [c for c in (scale or {}).values() if c not in labs]
        m = D[D["pathway"] == pw].groupby(cellk + dk, dropna=False)[labs + extra].mean().reset_index()
        for _, g in m.groupby(cellk):
            # an objective with no value in this cell (e.g. cost where a price
            # is missing) is left out of this cell's Pareto set and regret
            use = [l for l in labs if g[l].notna().any()]
            v = g[use].to_numpy()
            dominated = [(np.all(v <= v[i], axis=1) & np.any(v < v[i], axis=1)).any() for i in range(len(v))]
            if regret == "range":
                r = _range_regret(v)
            elif scale or regret == "weighted":
                best = v.min(0)
                den = np.array([g[scale[l]].loc[g[l].idxmin()] if l in (scale or {}) else abs(b)
                                for l, b in zip(use, best)], dtype=float)
                rel = (v - best) / np.maximum(np.abs(den), 1e-12)
                if regret == "weighted":
                    w = np.array([weights[l] for l in use], dtype=float)
                    r = rel @ (w / w.sum())
                else:
                    r = rel.max(1)
            else:
                r = _rel_regret(v)
            rows.append(g.assign(pathway=pw, pareto=~np.array(dominated), rel_regret=r))
    return pd.concat(rows, ignore_index=True)


def compromise(P, cellk=CELLK):
    """One design per pathway and cell: the Pareto design with the smallest
    worst relative regret (it is always Pareto: a dominated design has a larger
    or equal regret than the design dominating it)."""
    return P.loc[P.groupby(["pathway"] + cellk)["rel_regret"].idxmin()].reset_index(drop=True)


def _at(D, chosen, pw, dk, cellk):
    return D[D["pathway"] == pw].merge(chosen[chosen["pathway"] == pw][cellk + dk], on=cellk + dk)


def share_at(D, chosen, lab, cellk=CELLK, des=DES):
    """Share of samples where A beats B for impact `lab`, each pathway at its
    design in `chosen` (one row per pathway and cell); paired by sample_id."""
    a, b = _at(D, chosen, "A", des["A"], cellk), _at(D, chosen, "B", des["B"], cellk)
    w = a[cellk + ["sample_id", lab]].merge(b[cellk + ["sample_id", lab]], on=cellk + ["sample_id"],
                                            suffixes=("_A", "_B"))
    return (w[lab + "_A"] < w[lab + "_B"]).groupby([w[c] for c in cellk]).mean().rename("share_A_wins")


def pareto_span(D, P, labs, cellk=CELLK, des=DES):
    """For each impact and cell: min and max share of A wins over every
    (Pareto A design, Pareto B design) pair, and whether the verdict changes
    within that span (design_dependent)."""
    pa = P[P["pareto"] & (P["pathway"] == "A")][cellk + des["A"]]
    pb = P[P["pareto"] & (P["pathway"] == "B")][cellk + des["B"]]
    a = D[D["pathway"] == "A"].merge(pa, on=cellk + des["A"])[cellk + des["A"] + ["sample_id"] + labs]
    b = D[D["pathway"] == "B"].merge(pb, on=cellk + des["B"])[cellk + des["B"] + ["sample_id"] + labs]
    b = b.rename(columns={c: c + "_B" for c in des["B"] + labs})
    w = a.merge(b, on=cellk + ["sample_id"])
    keys = cellk + des["A"] + [c + "_B" for c in des["B"]]
    out = []
    for lab in labs:
        s = (w[lab] < w[lab + "_B"]).groupby([w[c] for c in keys], dropna=False).mean()
        mm = s.groupby(level=cellk).agg(["min", "max"])
        mm["design_dependent"] = mm["min"].map(robust) != mm["max"].map(robust)
        out.append(mm.assign(method=lab))
    return pd.concat(out)

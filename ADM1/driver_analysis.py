"""
driver_analysis.py
==================
What decides between Pathway A and Pathway B within a feedstock, province and
heat supply (decision log F28). Input: the paired results of the main sweep
(notebook step 8 or 9: one row per B point with its A point, A_minus_B) and the
sweep rows (sampled factors x_*, identical for A and B of a sample, common
random numbers).

Three measures, per cell (feedstock x province x heat supply x method):

 1. Spearman rank correlation of each factor with A - B. Marginal effect,
    monotonic, robust to scale; the sign says which way the factor pushes
    (positive: a higher value makes A worse relative to B).
 2. Standardized rank regression coefficients (SRRC): ordinary least squares
    on the ranks of A - B and of the factors, all standardized; R2 of that
    regression tells how much of A - B a monotonic additive model explains
    (Saltelli et al. 2004, Sensitivity Analysis in Practice, Wiley, ch. 1;
    Helton & Davis 2003, Reliab. Eng. Syst. Saf. 81:23, SRRC with Latin
    hypercube samples). SRRC is reliable for independent factors; the feed
    composition elements are correlated (feedstock_sampler, F16), so their
    SRRC split the shared effect and are read together with Spearman.
 3. Decision rules for contested cells (A wins in 10 to 90 % of samples): a
    classification tree of depth <= 3 on "A better" (scikit-learn
    DecisionTreeClassifier, leaves of at least 5 % of the samples), printed as
    if-then rules with the share of A wins in each leaf and the balanced
    accuracy of the tree on the same data (descriptive, not predictive: the
    point is a readable condition, e.g. "A wins when T <= 200 C and fD < x").

Factors: the sampled x_* columns (process parameters, feed composition comp_*,
feed moisture) that vary within the feedstock, plus the grid levels T, RT and
the B HRT. Province and heat supply define the cell, so they are not factors.
"""
import numpy as np
import pandas as pd

GRID = ["T", "RT", "HRT"]
CELL = ["feedstock", "context", "heat_config"]

# readable names for the report
LABELS = {
    "x_pw_ch4_multiplier": "PW CH4 multiplier (A)", "x_fD": "B degradability fD", "x_k_hyd": "B hydrolysis k_hyd",
    "x_f_sol": "B soluble fraction f_sol", "x_u_fc": "digestate FC position", "x_eps_HR": "heat recovery eps_HR",
    "x_MC_char": "hydrochar moisture", "x_nox_conv": "fuel-N to NOx", "x_s_to_so2": "S to SO2",
    "x_F_LOSS_HTC": "HTC heat loss", "x_DT_DEWATER_LOSS_K": "dewatering T loss", "x_PRESS_KWH_PER_T_DS": "press electricity",
    "x_DRYER_SEC_TH_MJ_PER_KG": "dryer specific heat", "x_T_SEP_C": "separation T", "x_F_LOSS_AD": "digester heat loss",
    "x_feed_WC": "feed moisture", "x_comp_C_feed": "feed C", "x_comp_H_feed": "feed H", "x_comp_N_feed": "feed N",
    "x_comp_S_feed": "feed S", "x_comp_O_feed": "feed O", "x_comp_Ash_feed": "feed ash", "x_comp_VM_feed": "feed VM",
    "x_comp_FC_feed": "feed FC", "T": "HTC temperature", "RT": "HTC time", "HRT": "B HRT",
}


def factor_table(df, pairs):
    """pairs (one method) joined with the sampled factors of each sample."""
    xcols = [c for c in df.columns if c.startswith("x_")]
    x = (df[df["pathway"] == "A"].drop_duplicates(["feedstock", "sample_id"])
         .set_index(["feedstock", "sample_id"])[xcols])
    return pairs.join(x, on=["feedstock", "sample_id"])


def _factors(d):
    """Factor columns that vary in d."""
    cand = [c for c in d.columns if c.startswith("x_")] + [g for g in GRID if g in d]
    return [c for c in cand if d[c].nunique(dropna=True) > 1]


def _std_ranks(a):
    r = pd.DataFrame(a).rank().to_numpy(float)
    sd = r.std(0)
    sd[sd == 0] = 1.0
    return (r - r.mean(0)) / sd


def cell_sensitivity(d, y="A_minus_B"):
    """Spearman and SRRC of every varying factor, and R2 of the rank regression."""
    f = _factors(d)
    d = d.dropna(subset=f + [y])
    Y = _std_ranks(d[[y]])[:, 0]
    X = _std_ranks(d[f])
    rho = X.T @ Y / len(Y)                                  # Spearman (correlation of ranks)
    beta, *_ = np.linalg.lstsq(X, Y, rcond=None)
    r2 = 1.0 - np.sum((Y - X @ beta) ** 2) / np.sum(Y ** 2)
    out = pd.DataFrame(dict(factor=f, spearman=rho, srrc=beta))
    out["label"] = out["factor"].map(LABELS).fillna(out["factor"])
    return out.sort_values("spearman", key=np.abs, ascending=False), float(r2)


def sensitivity(df, pairs, cells=CELL):
    """Long table: one row per cell and factor (spearman, srrc, rank of |spearman|,
    R2 of the cell, share of A wins)."""
    t = factor_table(df, pairs)
    rows = []
    for key, d in t.groupby(cells):
        s, r2 = cell_sensitivity(d)
        s["rank"] = np.arange(1, len(s) + 1)
        for c, v in zip(cells, key):
            s[c] = v
        s["R2"] = r2
        s["share_A_wins"] = d["A_better"].mean()
        rows.append(s)
    return pd.concat(rows, ignore_index=True)


def top_drivers(sens, n=3):
    """'factor (+0.62); factor (-0.40); ...' per cell, signed Spearman."""
    def fmt(g):
        g = g.nsmallest(n, "rank")
        return "; ".join(f"{l} ({r:+.2f})" for l, r in zip(g["label"], g["spearman"]))
    return sens.groupby(CELL).apply(fmt).rename("top drivers (Spearman with A-B)")


def decision_rules(d, max_depth=3, min_leaf=0.05, seed=0):
    """If-then rules of a shallow classification tree on A_better, with the share
    of A wins and the number of samples per leaf, and the balanced accuracy."""
    from sklearn.tree import DecisionTreeClassifier
    from sklearn.metrics import balanced_accuracy_score
    f = _factors(d)
    d = d.dropna(subset=f)
    X, y = d[f].to_numpy(float), d["A_better"].to_numpy(bool)
    clf = DecisionTreeClassifier(max_depth=max_depth, min_samples_leaf=max(1, int(min_leaf * len(d))),
                                 class_weight="balanced", random_state=seed).fit(X, y)
    acc = balanced_accuracy_score(y, clf.predict(X))
    tr, names, rules = clf.tree_, [LABELS.get(c, c) for c in f], []

    def walk(node, conds):
        if tr.children_left[node] == -1:
            idx = clf.apply(X) == node
            rules.append(dict(rule=" and ".join(conds) or "all", n=int(idx.sum()),
                              share_A_wins=float(y[idx].mean())))
            return
        nm, th = names[tr.feature[node]], tr.threshold[node]
        walk(tr.children_left[node], conds + [f"{nm} <= {th:.3g}"])
        walk(tr.children_right[node], conds + [f"{nm} > {th:.3g}"])

    walk(0, [])
    return pd.DataFrame(rules).sort_values("share_A_wins", ascending=False), float(acc)


def contested_rules(df, pairs, lo=0.10, hi=0.90, **kw):
    """decision_rules for every cell where A wins in lo..hi of the samples."""
    t = factor_table(df, pairs)
    out = {}
    for key, d in t.groupby(CELL):
        s = d["A_better"].mean()
        if lo <= s <= hi:
            out[key] = (s,) + decision_rules(d, **kw)
    return out

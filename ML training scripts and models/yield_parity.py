"""Predicted vs measured hydrochar yield, random vs grouped-by-study CV.

Question (Fabrice, team meeting): the yield model scores R2 0.87 in random
5-fold CV but 0.28 when whole studies are held out (grouped CV, C0). Is the
drop concentrated in some feedstock classes, or in some studies / labs (for
example studies that define or measure the yield differently)?

Method
- Model: the tuned XGBoost of the HADES surrogate for "Bio_char(%)"
  (htc_xgb_best_params.json), same 10 features, same data as the surrogate,
  used as is (938 rows, 866 with a measured yield, 122 studies; the F14
  composition cleaning applies to the feedstock sampler only, decision log F33).
- Out-of-fold predictions with (a) random 5-fold CV (shuffle, seed 11, as in
  the tuning) and (b) GroupKFold(5) on "Ref" (no study in both training and
  test fold; as in applicability_domain.py, Roberts et al. 2017, Ecography
  40:913).
- Feedstock classes from the "biomass" label by keyword (CLASS_RULES below);
  the four HADES feedstocks map to food waste, sewage sludge, manure and
  municipal solid waste.
- Per class and per study: n, R2, RMSE and mean bias (predicted - measured) of
  the grouped out-of-fold predictions. A study with a large |bias| over all
  its points is systematically off: consistent with a different yield
  definition or protocol (e.g. washed vs unwashed hydrochar, dry vs as-is
  basis) rather than random error. The dataset has no column for the yield
  definition, so this is an indication, not a proof.

Outputs (folder "parity"): yield_parity.png / .pdf, parity_by_class.csv,
parity_by_study.csv, parity_points.csv.

Usage: python "yield_parity.py"   (run from this folder)
"""
import json
import os

import numpy as np
import pandas as pd
from sklearn.metrics import mean_squared_error, r2_score
from sklearn.model_selection import GroupKFold, KFold, cross_val_predict
from xgboost import XGBRegressor

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "parity")
FEATURES = ["time (min)", "temp(C)", "VM(%)", "FC(%)", "Ci(%)", "Hi(%)",
            "Ni(%)", "Si(%)", "Ashi", "Sv_BL"]
TARGET = "Bio_char(%)"
BASE = dict(tree_method="hist", n_jobs=4, random_state=0)

# keyword rules, first match wins (labels are lower-cased); order matters:
# digestates and sludge/food-waste mixtures before their parents
CLASS_RULES = [
    ("Digestate", ("digestate",)),
    ("Other", ("paper",)),                     # pulp and paper industry sludge: not sewage sludge
    ("Sewage sludge", ("sewage", "sludge", "biosolid")),
    ("Manure", ("manure", "dung", "litter", "slurry")),
    ("Municipal solid waste", ("solid waste", "msw", "yard", "municipal")),
    ("Food waste and agro-food", ("food", "peel", "pomace", "pulp", "bsg", "brewer", "olive", "alperujo",
                                  "fruit", "potato", "coffee", "grape", "mycelia", "whey", "kitchen")),
    ("Algae", ("algae", "algal", "spirulina", "arthrospira", "chlorella", "macrophyte", "seaweed", "potamogeton", "microalga")),
    ("Lignocellulosic", ("straw", "wood", "sawdust", "stover", "residue", "bunch", "shell", "stalk", "leaves",
                         "miscanthus", "bamboo", "alnus", "corn", "husk", "grass", "bagasse", "cane", "opuntia")),
]
CLASS_ORDER = ["Food waste and agro-food", "Sewage sludge", "Manure", "Municipal solid waste",
               "Digestate", "Algae", "Lignocellulosic", "Other"]
# categorical palette, fixed order (validated default of the dataviz guidance, light mode)
COLORS = ["#257de0", "#f47230", "#00b894", "#f2a600", "#ee7fac", "#008a17", "#6a4ce2", "#9a9a9a"]


def feed_class(label):
    s = str(label).strip().lower()
    for name, keys in CLASS_RULES:
        if any(k in s for k in keys):
            return name
    return "Other"


def oof(df):
    """Out-of-fold predictions, random and grouped CV."""
    params = json.load(open(os.path.join(HERE, "htc_xgb_best_params.json")))[TARGET]["params"]
    X = df[FEATURES].apply(pd.to_numeric, errors="coerce")
    y = df[TARGET].to_numpy(float)
    mdl = XGBRegressor(**BASE, **params)
    p_rand = cross_val_predict(mdl, X, y, cv=KFold(5, shuffle=True, random_state=11))
    p_grp = cross_val_predict(mdl, X, y, cv=GroupKFold(5), groups=df["Ref"].astype(str))
    return p_rand, p_grp


def stats(g, col="pred_grouped"):
    e = g[col] - g["measured"]
    r2 = r2_score(g["measured"], g[col]) if len(g) > 2 and g["measured"].nunique() > 1 else np.nan
    return pd.Series(dict(n=len(g), studies=(g["Ref"].nunique() if "Ref" in g else 1), R2=r2,
                          RMSE=mean_squared_error(g["measured"], g[col]) ** 0.5,
                          bias=e.mean(), MAE=e.abs().mean()))


def plot(pts, by_class, path):
    import matplotlib.pyplot as plt
    plt.rcParams["font.family"] = "DejaVu Sans"
    ink, grid = "#333333", "#e5e5e5"
    fig, axes = plt.subplots(1, 3, figsize=(17, 6.2), gridspec_kw=dict(width_ratios=[1, 1, 1.05]))
    lims = (0, 105)

    def frame(ax, title):
        ax.plot(lims, lims, color="#999999", lw=1, zorder=1)
        for d in (10, -10):
            ax.plot(lims, (lims[0] + d, lims[1] + d), color="#cccccc", lw=0.8, ls=(0, (4, 3)), zorder=1)
        ax.set_xlim(lims); ax.set_ylim(lims); ax.set_aspect("equal")
        ax.set_xlabel("Measured yield (%)", fontsize=10, color=ink)
        ax.set_title(title, fontsize=11.5, color=ink, loc="left")
        ax.grid(color=grid, lw=0.6); ax.tick_params(colors=ink, labelsize=9)
        for s in ("top", "right"):
            ax.spines[s].set_visible(False)

    for ax, col, ttl in ((axes[0], "pred_random", "Random 5-fold CV"), (axes[1], "pred_grouped", "Grouped by study (5-fold)")):
        r2 = r2_score(pts["measured"], pts[col]); rmse = mean_squared_error(pts["measured"], pts[col]) ** 0.5
        frame(ax, f"{ttl}\nR² {r2:.2f} · RMSE {rmse:.1f} points")
        for c, colr in zip(CLASS_ORDER, COLORS):
            d = pts[pts["class"] == c]
            ax.scatter(d["measured"], d[col], s=14, color=colr, alpha=0.75, lw=0, label=f"{c} ({len(d)})", zorder=2)
    axes[0].set_ylabel("Predicted yield (%)", fontsize=10, color=ink)
    axes[1].legend(loc="upper left", fontsize=8, frameon=False, markerscale=1.4)

    # third panel: grouped CV, the 8 studies with the largest |mean bias| (>= 5 points) coloured, others grey
    ax = axes[2]
    st = pts.groupby("Ref").apply(lambda g: stats(g)).reset_index()
    st = st[st["n"] >= 5].assign(abs_bias=lambda t: t["bias"].abs()).sort_values("abs_bias", ascending=False)
    top = list(st.head(8)["Ref"])
    frame(ax, "Grouped CV: studies with the largest mean bias\n(other studies in grey)")
    ax.scatter(pts["measured"], pts["pred_grouped"], s=10, color="#cfcfcf", lw=0, zorder=2)
    for r, colr in zip(top, COLORS):
        d = pts[pts["Ref"] == r]
        b = d["pred_grouped"].sub(d["measured"]).mean()
        lab = f"{str(r)[:38]} ({d['biomass'].iloc[0][:18]}, n={len(d)}, bias {b:+.0f})"
        ax.scatter(d["measured"], d["pred_grouped"], s=18, color=colr, lw=0, alpha=0.9, label=lab, zorder=3)
    ax.legend(loc="upper left", fontsize=6.8, frameon=False)
    fig.text(0.01, 0.005, "Diagonal: perfect prediction; dashed: ±10 points. Same tuned XGBoost as the HADES surrogate, "
             "out-of-fold predictions. Grouped CV holds out whole studies, as for a new waste.", fontsize=8.5, color="#666666")
    fig.tight_layout(rect=(0, 0.03, 1, 1))
    fig.savefig(path + ".png", dpi=220, bbox_inches="tight", facecolor="white")
    fig.savefig(path + ".pdf", bbox_inches="tight", facecolor="white")


def main(data=None, out=None):
    """data: path of the HTC dataset (default: the surrogate's training file);
    out: output folder (default: parity/)."""
    global OUT
    OUT = out or OUT
    os.makedirs(OUT, exist_ok=True)
    df = pd.read_excel(data or os.path.join(HERE, "HTC_dataset_paper.xlsx"), "data")
    df = df[pd.to_numeric(df[TARGET], errors="coerce").notna()].reset_index(drop=True)
    p_rand, p_grp = oof(df)
    pts = pd.DataFrame(dict(Ref=df["Ref"].astype(str), biomass=df["biomass"].astype(str).str.strip().str.lower(),
                            measured=df[TARGET].astype(float), pred_random=p_rand, pred_grouped=p_grp,
                            T=df["temp(C)"], RT=df["time (min)"], Sv_BL=df["Sv_BL"], ash=df["Ashi"],
                            loading_g=pd.to_numeric(df["Biomass Loading(g)"], errors="coerce"),
                            reactor_ml=pd.to_numeric(df["size of reactor(ml)"], errors="coerce")))
    pts["class"] = pts["biomass"].map(feed_class)
    pts["err_grouped"] = pts["pred_grouped"] - pts["measured"]
    pts.to_csv(os.path.join(OUT, "parity_points.csv"), index=False)

    by_class = pd.concat([pts.groupby("class").apply(lambda g: stats(g, "pred_random")).add_suffix(" random")[["R2 random", "RMSE random"]],
                          pts.groupby("class").apply(stats)], axis=1).reindex(CLASS_ORDER)
    by_class.to_csv(os.path.join(OUT, "parity_by_class.csv"))
    by_study = pts.groupby("Ref").apply(stats).sort_values("bias", key=abs, ascending=False)
    by_study = by_study.join(pts.groupby("Ref")[["biomass", "class"]].first())
    by_study.to_csv(os.path.join(OUT, "parity_by_study.csv"))
    plot(pts, by_class, os.path.join(OUT, "yield_parity"))

    pd.set_option("display.width", 200)
    print("Overall: random R2 %.2f, grouped R2 %.2f" % (r2_score(pts.measured, pts.pred_random), r2_score(pts.measured, pts.pred_grouped)))
    print("\nBy feedstock class (grouped CV unless marked random):\n", by_class.round(2).to_string())
    big = by_study[(by_study["n"] >= 5)]
    share = (big["bias"].abs() >= 10).mean()
    print(f"\nStudies with >= 5 points: {len(big)}; with |mean bias| >= 10 points: {(big['bias'].abs() >= 10).sum()} ({share:.0%})")
    print("\nWorst 12 studies by |mean bias| (grouped CV, >= 5 points):\n",
          big.head(12)[["biomass", "class", "n", "bias", "RMSE", "R2"]].round(1).to_string())
    # how much of the grouped error is a per-study offset? share of squared error explained by study means
    sse = (pts["err_grouped"] ** 2).sum()
    within = ((pts["err_grouped"] - pts.groupby("Ref")["err_grouped"].transform("mean")) ** 2).sum()
    print(f"\nShare of the grouped squared error that is a constant offset per study: {1 - within / sse:.0%}")
    rho = pts.groupby("Ref").agg(bias=("err_grouped", "mean"), reactor_ml=("reactor_ml", "median"),
                                 Sv_BL=("Sv_BL", "median"), T=("T", "median")).corr(method="spearman")["bias"]
    print("Spearman of study bias with study reactor size, water/solids ratio, temperature:\n", rho.round(2).to_string())


if __name__ == "__main__":
    # optional: python yield_parity.py <dataset.xlsx> <output folder>
    import sys
    main(*(sys.argv[1:3]))

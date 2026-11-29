"""
decision_figure.py
==================
Where the A/B decision tips (decision log F28, F29): share of samples where
Pathway A has the lower impact, as a function of the process-water CH4
multiplier of Pathway A, the dominant driver of A - B (F28).

The multiplier is sampled uniformly in ln between 1/1.72 and 1.72 (C3b), so
bins of equal width in ln hold about the same number of samples. In each bin:
share of A wins over every other sampled factor and grid level (T, RT, B HRT)
of the cell, with a Wilson score 95 % interval (Wilson 1927, J. Am. Stat.
Assoc. 22:209). Samples of a cell are not independent across T, RT and HRT
(same sample_id), so the interval is indicative (it treats rows as independent).

Tipping multiplier: the multiplier at which the binned share crosses 50 %,
linear interpolation in ln between bin centres; None if the share stays on one
side over the whole range ("A never" / "A always" in the sampled range).

Figure: one panel per province, one line per feedstock, for one heat supply
and one indicator; x on a log scale, dashed line at 50 %, vertical line at
multiplier 1 (PW-ADM1 prediction as is). Colours: the four first slots of the
categorical palette, checked for colour-vision deficiency (validator of the
dataviz guidance, all checks pass, contrast below 3:1 on white for three of
them, hence distinct markers and a legend as second encoding, and the curves are
written to a table).
"""
import numpy as np
import pandas as pd

MULT = "x_pw_ch4_multiplier"
FEED_ORDER = ["food_waste", "ofmsw", "sewage_sludge", "dairy_manure"]
FEED_LABEL = {"food_waste": "Food waste", "ofmsw": "OFMSW", "sewage_sludge": "Sewage sludge",
              "dairy_manure": "Dairy manure"}
COLORS = {"food_waste": "#257de0", "ofmsw": "#f47230", "sewage_sludge": "#00b894", "dairy_manure": "#f2a600"}
MARKERS = {"food_waste": "o", "ofmsw": "s", "sewage_sludge": "^", "dairy_manure": "D"}
PROVINCE_NAME = {"QC": "Quebec", "ON": "Ontario", "MB": "Manitoba", "SK": "Saskatchewan", "AB": "Alberta",
                 "BC": "British Columbia", "NB": "New Brunswick", "NS": "Nova Scotia",
                 "PE": "Prince Edward Island", "NL": "Newfoundland and Labrador", "YT": "Yukon"}


def wilson(k, n, z=1.96):
    """Wilson score interval of a proportion k/n."""
    k, n = np.asarray(k, float), np.asarray(n, float)
    p = np.where(n > 0, k / np.maximum(n, 1), np.nan)
    den = 1 + z ** 2 / n
    c = (p + z ** 2 / (2 * n)) / den
    h = z * np.sqrt(p * (1 - p) / n + z ** 2 / (4 * n ** 2)) / den
    return c - h, c + h


def curves(t, n_bins=8, lo=1 / 1.72, hi=1.72):
    """Binned share of A wins against the multiplier, per feedstock, context and
    heat supply. t: pairs joined with the factors (driver_analysis.factor_table)."""
    edges = np.exp(np.linspace(np.log(lo), np.log(hi), n_bins + 1))
    t = t.assign(_bin=pd.cut(t[MULT], edges, include_lowest=True, labels=False))
    g = t.groupby(["feedstock", "context", "heat_config", "_bin"])["A_better"].agg(["sum", "count"]).reset_index()
    g["mult"] = np.sqrt(edges[g["_bin"].astype(int)] * edges[g["_bin"].astype(int) + 1])   # geometric centre
    g["share_A_wins"] = g["sum"] / g["count"]
    g["ci_lo"], g["ci_hi"] = wilson(g["sum"], g["count"])
    return g.rename(columns={"sum": "n_A_wins", "count": "n"}).drop(columns="_bin")


def tipping(c):
    """Multiplier where the share of A wins crosses 50 %, per cell."""
    rows = []
    for key, d in c.sort_values("mult").groupby(["feedstock", "context", "heat_config"]):
        x, y = np.log(d["mult"].to_numpy()), d["share_A_wins"].to_numpy() - 0.5
        tip, note = None, ""
        cross = np.where(np.sign(y[:-1]) != np.sign(y[1:]))[0]
        if len(cross):
            i = cross[0]
            tip = float(np.exp(x[i] - y[i] * (x[i + 1] - x[i]) / (y[i + 1] - y[i])))
            note = "A wins above" if y[i + 1] > y[i] else "A wins below"
        else:
            note = "A always" if (y > 0).all() else "A never"
        rows.append(dict(zip(["feedstock", "context", "heat_config"], key), tipping_multiplier=tip, note=note))
    return pd.DataFrame(rows)


def plot(c, heat_config, contexts, title, path=None, feeds=FEED_ORDER):
    """Small multiples: one panel per province, one line per feedstock."""
    import matplotlib.pyplot as plt
    from matplotlib.ticker import FuncFormatter, FixedLocator
    ink, grid = "#333333", "#e5e5e5"
    ncol = 4
    nrow = int(np.ceil((len(contexts) + 1) / ncol))
    fig, axes = plt.subplots(nrow, ncol, figsize=(3.1 * ncol, 2.5 * nrow), sharex=True, sharey=True)
    axes = axes.ravel()
    d0 = c[c["heat_config"] == heat_config]
    for ax, ctx in zip(axes, contexts):
        d = d0[d0["context"] == ctx]
        ax.axhline(0.5, color="#999999", lw=1, ls=(0, (4, 3)), zorder=1)
        ax.axvline(1.0, color="#999999", lw=1, zorder=1)
        for fs in feeds:
            e = d[d["feedstock"] == fs].sort_values("mult")
            if e.empty:
                continue
            ax.fill_between(e["mult"], e["ci_lo"], e["ci_hi"], color=COLORS[fs], alpha=0.12, lw=0, zorder=2)
            ax.plot(e["mult"], e["share_A_wins"], color=COLORS[fs], lw=2, marker=MARKERS[fs], ms=5,
                    mec="white", mew=1, zorder=3, label=FEED_LABEL[fs])
        ax.set_title(PROVINCE_NAME.get(ctx, ctx), fontsize=10, color=ink, loc="left")
        ax.set_xscale("log")
        ax.xaxis.set_major_locator(FixedLocator([0.6, 0.8, 1.0, 1.25, 1.7]))
        ax.xaxis.set_minor_locator(FixedLocator([]))
        ax.xaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{v:g}"))
        ax.set_xlim(1 / 1.75, 1.75)                     # sampled range 1/1.72 to 1.72 (C3b)
        ax.set_ylim(-0.02, 1.02)
        ax.yaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{v:.0%}"))
        ax.grid(axis="y", color=grid, lw=0.8)
        ax.tick_params(colors=ink, labelsize=8, length=0)
        for s in ("top", "right", "left"):
            ax.spines[s].set_visible(False)
        ax.spines["bottom"].set_color("#bbbbbb")
    # last free panel: legend and reading notes
    for ax in axes[len(contexts):]:
        ax.axis("off")
    lax = axes[len(contexts)]
    h, lab = axes[0].get_legend_handles_labels()
    lax.legend(h, lab, loc="upper left", frameon=False, fontsize=9, title="Feedstock", title_fontsize=9)
    lax.text(0.0, 0.30, "dashed: A and B equally often best\nvertical: PW-ADM1 methane as predicted\n"
             "band: 95 % Wilson interval", transform=lax.transAxes, fontsize=8, color="#666666", va="top")
    for ax in axes[(nrow - 1) * ncol:]:
        ax.set_xlabel("Process-water CH4 multiplier (A)", fontsize=8, color=ink)
    for ax in axes[::ncol]:
        ax.set_ylabel("Samples where A is better", fontsize=8, color=ink)
    fig.suptitle(title, x=0.01, ha="left", fontsize=11, color=ink)
    fig.tight_layout()
    if path:
        fig.savefig(path + ".png", dpi=300, bbox_inches="tight")
        fig.savefig(path + ".pdf", bbox_inches="tight")
    return fig

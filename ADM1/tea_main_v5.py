"""
Techno-economic step on main_v5 (Phase 3, partial): annualised capital per FU
of the HTC side (both pathways) and of B's digester, per capacity scenario.

What main_v5 cannot cost (tea_phase1.md Sec. 3): A's digester (no
adm1_V_feed_m3), upgrading (no biogas_m3), dewatering centrifuge (no source),
flue gas treatment and ash (prices pending), energy and revenues (gas prices
from utility schedules pending). Those need the next run and Phase 3b.

Annualised capital = CRF x FCI + maintenance (5 % FCI) x (1 + plant overhead
0.65) + taxes and insurance (1.5 % ISBL), per t DM (techno_economics.
annual_capital_per_FU). Labour is the same for A and B (log F46): left out.

usage: python tea_main_v5.py <points_dir> <out_csv>
"""
import csv
import glob
import os
import sys
from collections import defaultdict
from statistics import mean

import techno_economics as te

UNITS = ("reactor", "E1", "E2", "filter_press", "dryer", "boiler")


def point_rows(points_dir):
    """First row of each point file: the HTC and AD quantities per FU do not
    depend on the context or heat configuration (same point, same balances)."""
    for f in sorted(glob.glob(os.path.join(points_dir, "s*.csv"))):
        with open(f, encoding="utf-8") as fh:
            yield next(csv.DictReader(fh))


def cost_point(row):
    out = []
    caps = te.CAPACITY[row["feedstock"]]
    for scen, cap in caps.items():
        h = te.htc_side_isbl(row, cap)
        rec = dict(feedstock=row["feedstock"], pathway=row["pathway"], T=row["T"], RT=row["RT"],
                   W=row["W"], HRT=row["HRT"], sample_id=row["sample_id"], capacity=scen, cap_t_dm_d=cap,
                   V_R_m3=h["V_R_m3"], t_w_mm=h["t_w_mm"], n_vessels=h["n_vessels"],
                   A_E1_m2=h["A_E1_m2"], A_E2_m2=h["A_E2_m2"], flags=h["flags"])
        for u in UNITS:
            rec[f"capital_{u}"] = te.annual_capital_per_FU(h[u], cap)
        rec["capital_htc_side"] = sum(rec[f"capital_{u}"] for u in UNITS)
        if row["pathway"] == "B":
            d = te.digester_B_isbl(row, cap)
            rec["V_AD_m3"] = d["V_AD_m3"]
            rec["capital_digester"] = te.annual_capital_per_FU(d["digester"], cap)
        else:
            rec["V_AD_m3"] = ""
            rec["capital_digester"] = ""   # needs adm1_V_feed_m3 (next runs)
        out.append(rec)
    return out


def main(points_dir, out_csv):
    recs = [r for row in point_rows(points_dir) for r in cost_point(row)]
    keys = list(recs[0].keys())
    with open(out_csv, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=keys)
        w.writeheader()
        w.writerows(recs)
    # Design means over the samples.
    g = defaultdict(list)
    for r in recs:
        g[(r["feedstock"], r["pathway"], r["T"], r["RT"], r["HRT"], r["capacity"])].append(r)
    summ = out_csv.replace(".csv", "_design_means.csv")
    with open(summ, "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["feedstock", "pathway", "T", "RT", "HRT", "capacity", "n", "V_R_m3", "t_w_mm"]
                   + [f"capital_{u}" for u in UNITS] + ["capital_htc_side", "capital_digester"])
        for k, L in sorted(g.items()):
            dig = [float(r["capital_digester"]) for r in L if r["capital_digester"] != ""]
            w.writerow(list(k) + [len(L), round(mean(r["V_R_m3"] for r in L), 2),
                                  round(mean(r["t_w_mm"] for r in L), 1)]
                       + [round(mean(r[f"capital_{u}"] for r in L), 2) for u in UNITS]
                       + [round(mean(r["capital_htc_side"] for r in L), 2),
                          round(mean(dig), 2) if dig else ""])
    return out_csv, summ


if __name__ == "__main__":
    print(main(sys.argv[1], sys.argv[2]))

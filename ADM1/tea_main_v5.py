"""
Techno-economic step on main_v5 (Phase 3, partial): annualised capital per FU
of the HTC side incl. flue gas treatment (both pathways), B's digester and
B's digestate centrifuge, per capacity scenario.

What main_v5 cannot cost (tea_phase1.md Sec. 3): A's digester (no
adm1_V_feed_m3), upgrading (no biogas_m3), ash (no ash-specific landfill fee),
energy and revenues (not yet wired). Those need the next run.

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
        f = te.flue_gas_treatment(row, cap)
        fci_fgt = f["FCI_sncr"] + f["FCI_fabric_filter"]
        # FGT: capital charge + fixed O&M (EPA 1.5 %, RAINS 1 %) per FU.
        rec["capital_fgt"] = (te.crf() * fci_fgt + f["fixed_om_cad_per_yr"]) / (cap * 365.0)
        rec["reagent_fgt"] = f["reagent_cad_per_FU"]
        rec["flags"] += f["flags"]
        rec["capital_htc_side"] = sum(rec[f"capital_{u}"] for u in UNITS) + rec["capital_fgt"]
        if row["pathway"] == "B":
            d = te.digester_B_isbl(row, cap)
            rec["V_AD_m3"] = d["V_AD_m3"]
            rec["capital_digester"] = te.annual_capital_per_FU(d["digester"], cap)
            rec["capital_centrifuge"] = te.annual_capital_per_FU(te.dewatering_B_isbl(row, cap)["centrifuge"], cap)
        else:
            rec["V_AD_m3"] = ""
            rec["capital_digester"] = ""   # needs adm1_V_feed_m3 (next runs)
            rec["capital_centrifuge"] = ""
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
                   + [f"capital_{u}" for u in UNITS] + ["capital_fgt", "reagent_fgt", "capital_htc_side",
                                                       "capital_digester", "capital_centrifuge"])
        for k, L in sorted(g.items()):
            dig = [float(r["capital_digester"]) for r in L if r["capital_digester"] != ""]
            w.writerow(list(k) + [len(L), round(mean(r["V_R_m3"] for r in L), 2),
                                  round(mean(r["t_w_mm"] for r in L), 1)]
                       + [round(mean(r[f"capital_{u}"] for r in L), 2) for u in UNITS]
                       + [round(mean(r["capital_fgt"] for r in L), 2), round(mean(r["reagent_fgt"] for r in L), 2),
                          round(mean(r["capital_htc_side"] for r in L), 2),
                          round(mean(dig), 2) if dig else "",
                          round(mean(float(r["capital_centrifuge"]) for r in L), 2) if dig else ""])
    return out_csv, summ


if __name__ == "__main__":
    print(main(sys.argv[1], sys.argv[2]))

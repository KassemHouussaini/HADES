"""
displaced_heat_correction.py
============================
Emission limits and flue gas treatment for the displaced industrial heat mix,
applied after a sweep (decision log F23, F24, F27).

Why. The hydrochar boiler is capped at the limit values of Directive (EU)
2015/2193 and buys flue gas treatment for the excess (F19, F21). The heat it
displaces (coal, coke, heavy fuel oil, ... furnaces) comes from old ecoinvent
datasets that emit above those limits. Crediting a capped, treated boiler with
the avoided emissions of an uncontrolled one overstates the credit and favours
the pathway that makes more hydrochar (Pathway A). Here every displaced dataset
gets the same rule as the hydrochar boiler: the limit for its own fuel, the
excess removed and charged to the same ecoinvent treatment datasets.

Why after the run. The displaced mix enters a result only through the category
"Credit: industrial heat mix" (lca_contributions.category: exchanges of the
foreground activity qc_industrial_heat_mix), equal to -MJ_hydrochar x score of
1 MJ of the province's mix. The mix score of every province is recomputed with
corrected dataset scores and the credit column is rescaled; the simulations are
not rerun. Checked on the data: -credit / MJ_hydrochar must equal the
uncorrected mix score (check_credit).

Method, per displaced dataset (1 MJ of heat):
 1. Direct emissions read from the ecoinvent dataset itself: SO2, NOx, total
    PM and CO2 (fossil + non-fossil), kg per MJ of heat.
 2. Dry flue gas volume from the dataset's own CO2:
        V0 = n_CO2 x 22.414 Nm3/kmol x (F_d / F_c)          (0 % O2)
        V  = V0 x 20.9 / (20.9 - O2_ref)                    (at the reference O2)
    F_d (dry flue gas volume per heat input) and F_c (CO2 volume per heat input)
    are the fuel factors of US EPA, 40 CFR Part 60, Appendix A-7, Method 19,
    Table 19-2 (dscf and scf per 10^6 Btu, higher heating value). Both are at
    the same reference conditions, so their ratio is a volume of dry flue gas
    per volume of CO2 at stoichiometric combustion and needs no heating value
    or boiler efficiency. Values to check against the table before publication.
    Coal coke is not in the table: anthracite factors are used (coke and
    anthracite are both nearly pure carbon), an assumption.
 3. Limit per MJ = ELV x V. ELV and O2_ref: Directive (EU) 2015/2193, Annex II,
    Part 2, Table 1 (new plants other than engines and gas turbines), 1 to 5 MW
    footnotes as for the hydrochar boiler (F24); O2_ref 6 % for solid fuels,
    3 % for liquid and gaseous fuels (Annex II, introduction).
 4. Excess = max(0, emitted - limit), per pollutant; every flow of that
    pollutant (all compartments) is scaled down by the same factor.
 5. Corrected score per MJ = ecoinvent unit score - sum(removed x CF)
    + SO2 removed x score of "SOx retained, in hard coal flue gas
    desulfurisation" + NOx removed x score of "NOx retained, by selective
    catalytic reduction" (same datasets as the hydrochar boiler, F21). Dust has
    no treatment dataset: capped without burden, as for the hydrochar boiler.

    import displaced_heat_correction as dhc
    tables = dhc.corrected_mix_scores(CONTEXTS, METHODS, PROJECT, EI_NAME)
    dfc = dhc.correct(df, tables, METHODS)
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

CREDIT_CAT = "Credit: industrial heat mix"
MOLAR_VOLUME_NM3_PER_KMOL = 22.414         # ideal gas, 273.15 K, 101.325 kPa
MW_CO2 = 44.01                             # kg/kmol

# US EPA Method 19, Table 19-2: F_d (dscf/10^6 Btu) and F_c (scf CO2/10^6 Btu).
# Only the ratio F_d / F_c is used.
EPA_M19 = {
    "bituminous_coal": (9780.0, 1800.0),
    "anthracite":      (10100.0, 1970.0),
    "oil":             (9190.0, 1420.0),
    "natural_gas":     (8710.0, 1040.0),
    "propane":         (8710.0, 1190.0),
    "wood":            (9240.0, 1830.0),
}

# Directive (EU) 2015/2193 Annex II Part 2 Table 1, mg/Nm3 (F24). None = no
# limit in the directive for that fuel and pollutant.
#   other solid fuels: SO2 400; NOx 300, 500 at 1-5 MW (fn 23); dust 20, 50 at 1-5 MW (fn 25)
#   solid biomass: SO2 200, not applicable to exclusively woody biomass (fn 19);
#                  NOx and dust as other solid fuels
#   liquid fuels other than gas oil (HFO): SO2 350; NOx 300; dust 20, 50 at 1-5 MW (fn 26)
#   gas oil (light fuel oil): NOx 200
#   natural gas: NOx 100
#   gaseous fuels other than natural gas (propane): SO2 35; NOx 200
FUELS = {
    # dataset name fragment: (directive column, O2_ref %, EPA factors, {pollutant: ELV mg/Nm3})
    "hard coal":       ("other solid fuels", 6.0, "bituminous_coal", dict(SO2=400, NOx=500, PM=50)),
    "coal coke":       ("other solid fuels", 6.0, "anthracite", dict(SO2=400, NOx=500, PM=50)),
    "heavy fuel oil":  ("liquid fuels other than gas oil", 3.0, "oil", dict(SO2=350, NOx=300, PM=50)),
    "light fuel oil":  ("gas oil", 3.0, "oil", dict(SO2=None, NOx=200, PM=None)),
    "natural gas":     ("natural gas", 3.0, "natural_gas", dict(SO2=None, NOx=100, PM=None)),
    "propane":         ("gaseous fuels other than natural gas", 3.0, "propane", dict(SO2=35, NOx=200, PM=None)),
    "wood chips":      ("solid biomass (woody: no SO2 limit)", 6.0, "wood", dict(SO2=None, NOx=500, PM=50)),
}

# biosphere flow names (start of name, so regionalized "Sulfur dioxide, CA-QC" matches)
POLLUTANT_FLOWS = {
    "SO2": ("Sulfur dioxide",),
    "NOx": ("Nitrogen oxides",),
    "PM":  ("Particulate Matter",),
}
CO2_FLOWS = ("Carbon dioxide, fossil", "Carbon dioxide, non-fossil")


def fuel_of(name):
    """FUELS entry of a displaced heat dataset, from its name."""
    low = name.lower()
    for frag, spec in FUELS.items():
        if frag in low:
            return frag, spec
    raise KeyError(f"[displaced heat] no fuel class for dataset '{name}'")


def flue_gas_Nm3_per_MJ(co2_kg, epa_key, o2_ref):
    """Dry flue gas (Nm3 at o2_ref % O2) from the CO2 emitted per MJ of heat."""
    fd, fc = EPA_M19[epa_key]
    v0 = co2_kg / MW_CO2 * MOLAR_VOLUME_NM3_PER_KMOL * fd / fc
    return v0 * 20.9 / (20.9 - o2_ref)


def _is_air(exc):
    cats = exc.input.get("categories") or ()
    return bool(cats) and cats[0] == "air"


def direct_emissions(act):
    """{pollutant: [(exchange, kg)]} and CO2 kg of 1 unit of `act` (air only)."""
    out = {p: [] for p in POLLUTANT_FLOWS}
    co2 = 0.0
    prod = sum(e["amount"] for e in act.exchanges() if e["type"] == "production") or 1.0
    for e in act.biosphere():
        if not _is_air(e):
            continue
        n = e.input["name"]
        a = e["amount"] / prod
        if n.startswith(CO2_FLOWS):
            co2 += a
        for p, names in POLLUTANT_FLOWS.items():
            if n.startswith(names):
                out[p].append((e, a))
    return out, co2


def dataset_correction(act, sox_act, nox_act, methods, unit_score, cf_of):
    """Diagnostics and corrected score per method of 1 MJ of `act`."""
    frag, (column, o2, epa, elv) = fuel_of(act["name"])
    em, co2 = direct_emissions(act)
    V = flue_gas_Nm3_per_MJ(co2, epa, o2)
    row = dict(dataset=act["name"], location=act.get("location"), fuel=frag, column=column,
               O2_ref=o2, CO2_kg_per_MJ=co2, flue_gas_Nm3_per_MJ=V)
    removed = {}
    for p, flows in em.items():
        m = sum(a for _, a in flows)
        lim = None if elv[p] is None else elv[p] * 1e-6 * V
        conc = m / V * 1e6 if V > 0 else float("nan")
        exc_kg = 0.0 if lim is None else max(0.0, m - lim)
        row.update({f"{p}_kg_per_MJ": m, f"{p}_mg_Nm3": conc, f"{p}_ELV_mg_Nm3": elv[p],
                    f"{p}_removed_kg_per_MJ": exc_kg})
        removed[p] = (flows, (exc_kg / m) if m > 0 else 0.0, exc_kg)
    for lab, meth in methods.items():
        us = unit_score(act, meth)
        delta = 0.0
        for p, (flows, frac, _) in removed.items():
            if frac > 0:
                delta -= sum(a * frac * cf_of(e.input.key, meth) for e, a in flows)
        if removed["SO2"][2] > 0 and sox_act is not None:
            delta += removed["SO2"][2] * unit_score(sox_act, meth)
        if removed["NOx"][2] > 0 and nox_act is not None:
            delta += removed["NOx"][2] * unit_score(nox_act, meth)
        row[f"{lab} | ecoinvent"] = us
        row[f"{lab} | corrected"] = us + delta
    return row


def corrected_mix_scores(contexts, methods, project, ei_name):
    """For each province: score of 1 MJ of its displaced heat mix, as in
    ecoinvent and corrected. Returns dict(mix=DataFrame, datasets=DataFrame)."""
    import pandas as pd
    import bw2data as bd
    import lca_contexts as lcx
    import lca_contributions as lcc
    import sweep_engine as se
    sb = se._load("system_builder", "system_builder.py")
    bwl, hce = sb.bwl, sb.hce
    bd.projects.set_current(project)
    ei = bd.Database(ei_name)
    sox = bwl.find_exact(ei, hce.FLUE_GAS_SOX_DATASET[0], hce.FLUE_GAS_SOX_DATASET[2],
                         product=hce.FLUE_GAS_SOX_DATASET[1])
    nox = bwl.find_exact(ei, hce.FLUE_GAS_NOX_DATASET[0], hce.FLUE_GAS_NOX_DATASET[2],
                         product=hce.FLUE_GAS_NOX_DATASET[1])
    ds_rows, mix_rows, done = [], [], {}
    for c in contexts:
        p = lcx.get_preset(c)
        shares = lcx.heat_mix_shares(p)
        comp = bwl.resolve_heat_mix(ei, lcx.heat_mix_datasets(p), shares.keys(), p["location_priority"])
        mix = {lab: [0.0, 0.0] for lab in methods}
        for g, entries in comp.items():
            for act, w in entries:
                if act.key not in done:
                    done[act.key] = dataset_correction(act, sox, nox, methods, lcc.unit_score, lcc.cf_of)
                    ds_rows.append(done[act.key])
                r = done[act.key]
                for lab in methods:
                    mix[lab][0] += shares[g] * w * r[f"{lab} | ecoinvent"]
                    mix[lab][1] += shares[g] * w * r[f"{lab} | corrected"]
        for lab, (old, new) in mix.items():
            mix_rows.append(dict(context=c, method=lab, mix_score_ecoinvent=old, mix_score_corrected=new,
                                 ratio=new / old if old else float("nan")))
    return dict(mix=pd.DataFrame(mix_rows), datasets=pd.DataFrame(ds_rows))


def check_credit(df, tables, methods, rtol=1e-3):
    """-credit / MJ_hydrochar of the sweep rows must equal the uncorrected mix
    score: proof that the credit column is exactly MJ x mix score. Returns the
    largest relative difference per method."""
    mix = tables["mix"].set_index(["context", "method"])["mix_score_ecoinvent"]
    out = {}
    for lab in methods:
        col = f"{lab} | {CREDIT_CAT}"
        d = df[(df["MJ_hydrochar"] > 0) & df[col].notna()]
        implied = -d[col] / d["MJ_hydrochar"]
        ref = mix.xs(lab, level="method").reindex(d["context"]).to_numpy()
        rel = ((implied.to_numpy() - ref) / ref)
        out[lab] = float(abs(rel).max()) if len(rel) else float("nan")
        if out[lab] > rtol:
            raise ValueError(f"[displaced heat] credit is not MJ x mix score for {lab}: "
                             f"max relative difference {out[lab]:.2e}")
    return out


def correct(df, tables, methods):
    """Copy of the sweep rows with the heat mix credit and the totals corrected."""
    out = df.copy()
    ratio = tables["mix"].set_index(["context", "method"])["ratio"]
    for lab in methods:
        col = f"{lab} | {CREDIT_CAT}"
        r = ratio.xs(lab, level="method").reindex(out["context"]).to_numpy()
        new = out[col].to_numpy() * r
        out[lab] = out[lab] + (new - out[col].to_numpy())
        out[col] = new
    out["displaced_heat_corrected"] = True
    return out


# -----------------------------------------------------------------------------
# Robustness variants of the displaced heat (decision log F32, F33)
# -----------------------------------------------------------------------------
# All variants use the dataset scores held to the emission limits (above).
#   at_limits     the provincial NRCan mix (= corrected_mix_scores)
#   marginal_ng   hydrochar displaces natural gas heat everywhere: the four
#                 industrial boiler and furnace datasets of
#                 hydrochar_enduse.NG_INDUSTRIAL_HEAT with their weights (a
#                 marginal-supplier reading of Guillaume's comment, meeting of
#                 2026-11-30; natural gas as the marginal industrial fuel in
#                 Canada is an assumption to source)
#   no_coke       the provincial mix without "coke and coke oven gas": in Ontario
#                 it is mostly blast-furnace coke, a reductant that a hydrochar
#                 boiler does not replace; the other fuels keep their PJ weights
# Each variant is applied like the correction: the stored credit (ecoinvent mix)
# is multiplied by variant score / ecoinvent mix score.
COKE_DATASET = "heat production, at coal coke industrial furnace 1-10MW"


def mix_variants(contexts, methods, project, ei_name):
    """DataFrame (context, method, ecoinvent, at_limits, marginal_ng, no_coke):
    score of 1 MJ of displaced heat under each variant."""
    import pandas as pd
    import bw2data as bd
    import lca_contexts as lcx
    import lca_contributions as lcc
    import sweep_engine as se
    sb = se._load("system_builder", "system_builder.py")
    bwl, hce = sb.bwl, sb.hce
    bd.projects.set_current(project)
    ei = bd.Database(ei_name)
    sox = bwl.find_exact(ei, hce.FLUE_GAS_SOX_DATASET[0], hce.FLUE_GAS_SOX_DATASET[2], product=hce.FLUE_GAS_SOX_DATASET[1])
    nox = bwl.find_exact(ei, hce.FLUE_GAS_NOX_DATASET[0], hce.FLUE_GAS_NOX_DATASET[2], product=hce.FLUE_GAS_NOX_DATASET[1])
    done, rows = {}, []

    def scores(act):
        if act.key not in done:
            done[act.key] = dataset_correction(act, sox, nox, methods, lcc.unit_score, lcc.cf_of)
        return done[act.key]

    for c in contexts:
        p = lcx.get_preset(c)
        prio = p["location_priority"]
        entries = [e for grp in lcx.heat_mix_datasets(p).values() for e in grp]          # (name, product, PJ)
        acts = [(bwl.find_exact(ei, n, prio, product=prod), float(w), n) for n, prod, w in entries]
        ng = [(bwl.find_exact(ei, n, prio, product=prod), float(w)) for n, prod, w in hce.NG_INDUSTRIAL_HEAT]
        for lab in methods:
            tot = sum(w for _, w, _ in acts)
            eco = sum(w * scores(a)[f"{lab} | ecoinvent"] for a, w, _ in acts) / tot
            lim = sum(w * scores(a)[f"{lab} | corrected"] for a, w, _ in acts) / tot
            keep = [(a, w) for a, w, n in acts if n != COKE_DATASET]
            noc = sum(w * scores(a)[f"{lab} | corrected"] for a, w in keep) / sum(w for _, w in keep)
            mng = sum(w * scores(a)[f"{lab} | corrected"] for a, w in ng) / sum(w for _, w in ng)
            rows.append(dict(context=c, method=lab, ecoinvent=eco, at_limits=lim, marginal_ng=mng, no_coke=noc))
    return pd.DataFrame(rows)


def apply_variant(df, variants, methods, variant):
    """Copy of the sweep rows with the displaced-heat credit of `variant`."""
    out = df.copy()
    v = variants.set_index(["context", "method"])
    for lab in methods:
        col = f"{lab} | {CREDIT_CAT}"
        r = (v[variant] / v["ecoinvent"]).xs(lab, level="method").reindex(out["context"]).to_numpy()
        new = out[col].to_numpy() * r
        out[lab] = out[lab] + (new - out[col].to_numpy())
        out[col] = new
    out["displaced_heat_variant"] = variant
    return out

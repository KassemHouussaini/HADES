"""
contribution_breakdown.py
=========================
Finer contribution analysis for the design tradeoff of main_v4 (decision log F35).

main_v4 showed that going from 180 C / 60 min to 220 C / 240 min worsens
climate change but improves ecosystem quality, and the step that moves most
is "Hydrochar combustion and ash disposal" (lca_contributions.CATS[4]):
-568 PDF.m2.yr per dry tonne (A, gas heat, pooled). That group holds three
different things:
  stack emissions   biosphere flows of the hydrochar boiler (SO2, NOx, PM,
                    N2O, CO, CH4; system_builder.build_hydrochar_combustion_exchanges)
  flue gas treatment ecoinvent "SOx retained" / "NOx retained" bought for the
                    SO2 and NOx removed to meet the limits (F21; add_flue_gas_treatment)
  ash disposal      hydrochar_enduse.ASH_DISPOSAL_DATASET (sweep_engine.resolve_context):
                    "market for bottom ash, MSWI, biowaste" since F36; up to
                    main_v4 "market for wood ash mixture, pure", whose EQ score
                    came 99.5 % from its landfarming share (Al and Fe to
                    agricultural soil, long-term ecotoxicity of IMPACT World+,
                    Bulle et al. 2019, Int J LCA 24:1653; Paper 1 revision R2)
This module rebuilds a few representative points in memory (no sweep rerun),
splits that group into the three parts, and scores every damage subcategory
of IMPACT World+ (e.g. "Freshwater ecotoxicity, long term" vs "short term"),
so the mechanism behind the tradeoff can be named before it is published.
The other groups keep the categories of lca_contributions.category.

Scoring reuses sweep_engine.score (foreground walk x precomputed unit scores
and characterization factors), so the subcategories of one area sum to its
total exactly as the sweep does (checked by `check_totals`).
"""
import contextlib
import io
import json

import pandas as pd

ASH, STACK, FGT = "Ash disposal", "Hydrochar boiler stack emissions", "Flue gas treatment (SOx, NOx retained)"


def fine_category(lcc):
    """category(parent_code, exc) of lca_contributions with CATS[4] split in three."""
    def category(parent_code, exc):
        if lcc.is_ash_disposal(exc.input["name"]):   # bottom ash (F36) or wood ash (main_v4)
            return ASH
        if parent_code == "heat_prod_hydrochar":
            return STACK if exc["type"] == "biosphere" else FGT
        return lcc.category(parent_code, exc)
    return category


def fine_cats(lcc):
    return [c for c in lcc.CATS if c != lcc.CATS[4]] + [STACK, FGT, ASH]


def subcategory_methods(bd_methods, iw_damage, areas=("Ecosystem quality", "Human health")):
    """{label: method} for every IMPACT World+ damage subcategory of `areas`
    present in the project (method tuples are (iw_damage, area, category)),
    plus the area totals ("Total ..."), labelled "area | category"."""
    out = {}
    for m in sorted(bd_methods):
        if len(m) == 3 and m[0] == iw_damage and m[1] in areas:
            out[f"{m[1]} | {m[2]}"] = m
    return out


def pick_points(points, designs=((180, 60), (220, 240)), sample_id=0, hrt_B=50.0, feedstocks=None):
    """Representative points: one sample, every feedstock (or `feedstocks`),
    both pathways, the designs in `designs` (T, RT); B at HRT hrt_B."""
    keep = []
    for p in points:
        if p.get("sample_id") != sample_id or (p["T"], p["RT"]) not in set(designs):
            continue
        if feedstocks and p.get("feedstock_label", p["feedstock_type"]) not in feedstocks:
            continue
        if p["pathway"] == "B" and float(p.get("HRT", 30)) != float(hrt_B):
            continue
        keep.append(p)
    return keep


def breakdown(points, contexts, heat_configs, methods, project, ei_name):
    """Long table: one row per point x context x heat configuration x method x
    fine category, value per functional unit (as the sweep: per dry tonne when
    fu_basis is "dry"). Serial; about one ADM1 spin-up per point."""
    import bw2data as bd
    from sweep_engine import (Adm1Memo, _load, _unit_scores_one_method, background_keys, build_point,
                              install_ml_cache, resolve_context, score)
    bd.projects.set_current(project)
    sb = _load("system_builder", "system_builder.py")
    lcx = _load("lca_contexts", "lca_contexts.py")
    lcc = _load("lca_contributions", "lca_contributions.py")
    deps = [d for d in bd.databases[ei_name].get("depends", [])
            if "biosphere" in d.lower() and "spatialized" not in d.lower()]
    sb.bwl.GENERIC_FLOW_DB = deps[0] if deps else "biosphere3"
    ei, bios = bd.Database(ei_name), bd.Database(sb.bwl.GENERIC_FLOW_DB)
    memo = Adm1Memo(sb).install()
    install_ml_cache(sb)
    with contextlib.redirect_stdout(io.StringIO()):
        rcs = {c: resolve_context(ei, c, sb, lcx) for c in contexts}

    # 1. build every point once per context and heat configuration (kept in memory)
    built, acts, flows = [], {}, {}
    for i, p in enumerate(points):
        memo.clear()
        for c, rc in rcs.items():
            for h in heat_configs:
                wt, _ = build_point(sb, ei, bios, rc, p, h)
                a, f = background_keys(wt)
                acts.update(a)
                flows.update(f)
                built.append((p, c, h, wt))
        print(f"  built {i + 1}/{len(points)}: {p['point_id']}", flush=True)

    # 2. unit scores and CFs for every method (one factorization per method)
    mk = {lab: json.dumps(list(m)) for lab, m in methods.items()}
    scores = {"unit_scores": {k: {} for k in acts}, "cfs": {}}
    for lab, m in methods.items():
        for k, v in _unit_scores_one_method(acts, m, lcc).items():
            scores["unit_scores"][k][mk[lab]] = v
        scores["cfs"][mk[lab]] = {k: lcc.cf_of(fl.key, m) for k, fl in flows.items()}
        print(f"  scored: {lab}", flush=True)

    # 3. score with the fine categories
    cat, cats = fine_category(lcc), fine_cats(lcc)
    rows = []
    lab_of = {v: k for k, v in mk.items()}
    for p, c, h, wt in built:
        imp, missing = score(wt, scores, cat, cats)
        if missing:
            raise RuntimeError(f"{p['point_id']}: {len(missing)} background keys without unit score")
        for m, by_cat in imp.items():
            for k, v in by_cat.items():
                rows.append(dict(point_id=p["point_id"], pathway=p["pathway"],
                                 feedstock=p.get("feedstock_label", p["feedstock_type"]),
                                 T=p["T"], RT=p["RT"], HRT=p.get("HRT", 30), context=c, heat_config=h,
                                 method=lab_of[m], category=k, value=v))
    return pd.DataFrame(rows)


def check_totals(bk, rel_tol=1e-6):
    """Subcategories of each area must sum to the area's "Total ..." method,
    per point, context and heat configuration. Returns the largest relative gap."""
    t = bk.groupby(["point_id", "context", "heat_config", "method"])["value"].sum().reset_index()
    t["area"] = t["method"].str.split(" | ", regex=False).str[0]
    t["is_total"] = t["method"].str.split(" | ", regex=False).str[1].str.lower().str.startswith("total")
    key = ["point_id", "context", "heat_config", "area"]
    tot = t[t["is_total"]].set_index(key)["value"]
    sub = t[~t["is_total"]].groupby(key)["value"].sum()
    gap = ((sub - tot.reindex(sub.index)).abs() / tot.reindex(sub.index).abs().clip(lower=1e-15)).max()
    if gap > rel_tol:
        print(f"[check_totals] subcategories differ from the total by up to {gap:.2e} (relative); "
              "the total may contain categories not listed separately")
    return gap


def design_delta(bk, hi=(220, 240), lo=(180, 60)):
    """Change hi minus lo (T, RT), per pathway, method and fine category,
    averaged over feedstocks and contexts present. Totals rows excluded."""
    b = bk[~bk["method"].str.split(" | ", regex=False).str[1].str.lower().str.startswith("total")]
    key = ["pathway", "feedstock", "context", "heat_config", "method", "category"]
    h = b[(b["T"] == hi[0]) & (b["RT"] == hi[1])].groupby(key)["value"].sum()
    l = b[(b["T"] == lo[0]) & (b["RT"] == lo[1])].groupby(key)["value"].sum()
    d = (h - l).dropna().groupby(level=["pathway", "method", "category"]).mean()
    return d.unstack("category").fillna(0.0)

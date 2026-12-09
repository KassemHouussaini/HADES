"""
ash_correction.py
=================
Applies decision log F36 (boiler ash to "market for bottom ash, MSWI, biowaste"
instead of "market for wood ash mixture, pure") to the point files of a sweep
that was run with wood ash (main_v4), without rerunning ADM1.

Logic (exact, the LCA is linear in the ash amount):
  The ash enters the system once, as a technosphere input of the FU activity
  (system_builder.build_system):
      amount = sign x ash_kg        sign = sign of the dataset's production
                                    exchange (system_builder._waste_input_amount)
  and the sweep engine scores it as amount x unit score (sweep_engine.score),
  in the group "Hydrochar combustion and ash disposal" (lca_contributions
  .CATS[4]). Changing the dataset changes each impact by
      delta = ash_kg x (s_new - s_old),   s = sign x unit score (per kg ash)
  and nothing else (the ash dataset depends neither on the province nor on
  the heat supply: GLO / RoW markets).

Ash mass per FU, recovered from the stored boiler quantities:
  hydrochar_enduse.compute_enduse_quantities computes
      PM_uncapped = PM_TOTAL_COAL_KG_PER_MJ x MJ_heat x Ash_char / ASH_COAL_PCT
      PM_comb     = min(PM_uncapped, limit),  PM_removed = PM_uncapped - PM_comb
      ash_kg      = m_dry_char x Ash_char / 100
  so  Ash_char = (PM_comb + PM_removed) / (PM_TOTAL_COAL_KG_PER_MJ x MJ_heat) x ASH_COAL_PCT
  with PM_comb, PM_removed, MJ_hydrochar and HC_dry_mass_kg all stored per FU
  and scaled by the same fu_factor (sweep_engine.FU_ADDITIVE), so the ratio is
  unaffected by the functional unit. Points written after F36 store
  enduse_ash_kg directly and that value is used instead.

Check: `check_points` rebuilds points with the current code (bottom ash) and
computes them with a full Brightway LCA (sweep_engine.validate_point); the
corrected values must match.
"""
import glob
import json
import os

import numpy as np
import pandas as pd

WOOD_ASH = ("market for wood ash mixture, pure", ["RoW", "GLO"])   # main_v4 and earlier


def ash_kg(df, hce):
    """Boiler ash per FU (kg) for every row of a point DataFrame (see module
    docstring). Rows without hydrochar energy get 0."""
    if "enduse_ash_kg" in df and df["enduse_ash_kg"].notna().all():
        return df["enduse_ash_kg"].astype(float)
    MJ = df["MJ_hydrochar"].astype(float)
    pm = df["enduse_PM_comb_kg"].astype(float) + df["enduse_PM_removed_kg"].astype(float)
    with np.errstate(divide="ignore", invalid="ignore"):
        ash_pct = pm / (hce.PM_TOTAL_COAL_KG_PER_MJ * MJ) * hce.ASH_COAL_PCT
    out = df["HC_dry_mass_kg"].astype(float) * ash_pct / 100.0
    return out.where(MJ > 0, 0.0)


def _signed_unit_score(act, method, lcc):
    """Score of 1 kg of ash sent to `act`, as the sweep books it: the input
    amount carries the sign of the dataset's production exchange
    (system_builder._waste_input_amount)."""
    prod = [e["amount"] for e in act.exchanges() if e["type"] == "production"]
    sign = float(np.sign(prod[0])) if prod and prod[0] != 0 else 1.0
    return sign, sign * float(lcc.unit_score(act, method))


def per_kg_scores(methods_by_label, project, ei_name, old_scores_path, new_scores_path, se, sb):
    """Per-kg ash scores of the old (wood ash) and new (hce.ASH_DISPOSAL_DATASET)
    datasets for every method, as a DataFrame indexed by method label.
    Also writes new_scores_path: the old sweep's unit scores plus the new ash
    dataset, so that sweep_engine.validate_point can score rebuilt points.
    Stops if the wood ash dataset found is not the one the old sweep used."""
    import bw2data as bd
    bd.projects.set_current(project)
    lcc = se._load("lca_contributions", "lca_contributions.py")
    ei = bd.Database(ei_name)
    old_act = sb.bwl.find_exact(ei, *WOOD_ASH)
    new_act = sb.bwl.find_exact(ei, *sb.hce.ASH_DISPOSAL_DATASET)
    scores = json.load(open(old_scores_path))
    k_old, k_new = se.key_str(old_act), se.key_str(new_act)
    if k_old not in scores["unit_scores"]:
        raise RuntimeError(f"{WOOD_ASH[0]} {k_old} is not in {old_scores_path}: "
                           "the old sweep used another ash dataset")
    rows = []
    for lab, m in methods_by_label.items():
        mk = json.dumps(list(m))
        s_old_sign, s_old = _signed_unit_score(old_act, m, lcc)
        s_new_sign, s_new = _signed_unit_score(new_act, m, lcc)
        # the stored unit score of the old dataset must be the one recomputed now
        stored = scores["unit_scores"][k_old][mk]
        if not np.isclose(s_old_sign * stored, s_old, rtol=1e-6, atol=1e-15):
            raise RuntimeError(f"{lab}: wood ash unit score {stored} in {old_scores_path} "
                               f"differs from a new LCA ({s_old_sign * s_old}); background changed?")
        scores["unit_scores"].setdefault(k_new, {})[mk] = s_new_sign * s_new
        rows.append(dict(method=lab, old_per_kg=s_old, new_per_kg=s_new, delta_per_kg=s_new - s_old))
    os.makedirs(os.path.dirname(new_scores_path), exist_ok=True)
    json.dump(scores, open(new_scores_path, "w"))
    return pd.DataFrame(rows).set_index("method")


def correct(df, per_kg, hce, ash_group):
    """Point DataFrame with the ash dataset changed: totals and the
    `ash_group` contribution column shifted by ash_kg x delta_per_kg; adds
    enduse_ash_kg and ash_corrected. Rows with an error keep NaN impacts."""
    out = df.copy()
    a = ash_kg(out, hce)
    for lab, r in per_kg.iterrows():
        d = a * float(r["delta_per_kg"])
        out[lab] = out[lab] + d
        col = f"{lab} | {ash_group}"
        if col in out:
            out[col] = out[col] + d
    out["enduse_ash_kg"] = a
    out["ash_corrected"] = f"{WOOD_ASH[0]} -> {hce.ASH_DISPOSAL_DATASET[0]} (F36)"
    return out


def correct_folder(src_dir, dst_dir, per_kg, hce, ash_group):
    """Correct every point file of src_dir into dst_dir (same file names).
    Files already in dst_dir are overwritten. Returns the number of files."""
    os.makedirs(dst_dir, exist_ok=True)
    if os.path.abspath(src_dir) == os.path.abspath(dst_dir):
        raise ValueError("source and destination folders must differ")
    files = sorted(glob.glob(os.path.join(src_dir, "*.csv")))
    for f in files:
        correct(pd.read_csv(f), per_kg, hce, ash_group).to_csv(os.path.join(dst_dir, os.path.basename(f)),
                                                              index=False)
    return len(files)


def check_points(points, points_dir, contexts_heat, methods_by_label, project, ei_name, scores_path, se,
                 rel_tol=1e-4):
    """Corrected stored values vs a full Brightway LCA of the same points
    rebuilt with the current code (sweep_engine.validate_point). points: the
    point dicts to check; contexts_heat: [(context, heat_config), ...].
    Returns a DataFrame; raises AssertionError above rel_tol."""
    rows = []
    for pt in points:
        stored = pd.read_csv(os.path.join(points_dir, f"{pt['point_id']}.csv"))
        for c, h in contexts_heat:
            bw = se.validate_point(pt, c, h, methods_by_label, project, ei_name, scores_path)
            st = stored[(stored["context"] == c) & (stored["heat_config"] == h)].iloc[0]
            for _, r in bw.iterrows():
                v = float(st[r["method"]])
                rows.append(dict(point_id=pt["point_id"], pathway=pt["pathway"], context=c, heat_config=h,
                                 method=r["method"], corrected=v, brightway=r["brightway"],
                                 rel_diff=abs(v - r["brightway"]) / max(1e-12, abs(r["brightway"]))))
    out = pd.DataFrame(rows)
    bad = out[out["rel_diff"] > rel_tol]
    if len(bad):
        raise AssertionError(f"corrected values differ from a full Brightway LCA:\n{bad}")
    return out

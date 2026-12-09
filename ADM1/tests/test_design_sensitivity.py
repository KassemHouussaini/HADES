"""design_sensitivity: points around the optima and the A vs B comparison (F37)."""
import os
import sys

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import design_sensitivity as dsn  # noqa: E402

FIX = dict(COD_target=25.0, TS_target=0.10, fu_basis="dry")


def _pt(fl, P, T, RT, W=0.85, H=30.0, sid=0):
    return dict(point_id=f"s{sid:05d}_{fl}_T{T}_RT{RT}_{P}_W{round(W*100)}_HRT{H:g}", sample_id=sid,
                pathway=P, feedstock_type=fl, feedstock_label=fl, T=T, RT=RT, HRT=H,
                target_moisture_HTC=W, x={"comp_C_feed": 47.0}, params={"pw_ch4_multiplier": 1.1},
                feed={"WC": 80.0}, **FIX)


def test_make_points_one_lever_at_a_time():
    pts = [_pt("food_waste", "A", 180, 60), _pt("food_waste", "A", 200, 60),
           _pt("food_waste", "B", 180, 60, H=50.0), _pt("food_waste", "B", 180, 60, H=30.0),
           _pt("dairy_manure", "A", 180, 240), _pt("dairy_manure", "A", 180, 60)]
    out = dsn.make_points(pts)
    ids = [p["point_id"] for p in out]
    assert len(ids) == len(set(ids))
    # A at its design: 2 water + 3 COD + 2 HRT levels; B: 2 water + 3 TS levels; non-optimal designs skipped
    fa = [p for p in out if p["feedstock_label"] == "food_waste" and p["pathway"] == "A"]
    fb = [p for p in out if p["feedstock_label"] == "food_waste" and p["pathway"] == "B"]
    ma = [p for p in out if p["feedstock_label"] == "dairy_manure"]
    assert len(fa) == 7 and len(fb) == 5 and len(ma) == 7
    assert all(p["RT"] == 60 for p in fa) and all(p["HRT"] == 50.0 for p in fb) and all(p["RT"] == 240 for p in ma)
    orig = {q["point_id"]: q for q in pts}
    for p in out:                                   # exactly one key differs from the main-run point
        o = orig[p["point_id"].split("__")[0]]
        diff = [k for k in dsn.BASE_LEVELS if not np.isclose(p.get(k), o.get(k))]
        assert diff == [dict(W="target_moisture_HTC", COD="COD_target", TS="TS_target",
                             HRT_A="HRT")[p["x"]["sens_lever"]]]
        assert p["params"] == {"pw_ch4_multiplier": 1.1} and p["x"]["comp_C_feed"] == 47.0
    und = [p for p in fa if p["x"]["sens_lever"] == "COD" and p["COD_target"] >= dsn.UNDILUTED]
    assert len(und) == 1 and und[0]["point_id"].endswith("__CODundiluted")
    h50 = [p for p in fa if p["x"]["sens_lever"] == "HRT_A" and p["HRT"] == 50.0]
    assert len(h50) == 1 and h50[0]["point_id"].endswith("__HRT_A50d")
    assert pts[0]["COD_target"] == 25.0 and "sens_lever" not in pts[0]["x"]   # originals untouched


def _rows(points, val):
    """result rows: one context and heat supply, impact = val(point)."""
    return pd.DataFrame([dict(point_id=p["point_id"], pathway=p["pathway"], feedstock=p["feedstock_label"],
                              context="ON", heat_config="all_ng", sample_id=p["sample_id"], T=p["T"],
                              RT=p["RT"], HRT=p["HRT"], W=p["target_moisture_HTC"], GWP=val(p),
                              x_sens_lever=p["x"].get("sens_lever"), x_sens_level=p["x"].get("sens_level"))
                         for p in points])


def test_compare_pairs_variant_with_the_right_base():
    main = [_pt("food_waste", P, 180, 60, H=(30.0 if P == "A" else 50.0), sid=s) for P in "AB" for s in range(10)]
    sens = dsn.make_points(main)
    # base: A better in every sample; undiluted COD makes A worse; 6 % solids leaves A ahead
    val = lambda p: (-10.0 if p["pathway"] == "A" else -5.0) + (
        20.0 if p["pathway"] == "A" and p.get("COD_target", 25) >= dsn.UNDILUTED else 0.0)
    res = dsn.compare(_rows(main, val), _rows(sens, val), ["GWP"])
    r = res.set_index(["lever", "level"])
    assert r.loc[("base", ""), "share_A_wins"] == 1.0 and r.loc[("base", ""), "n"] == 10
    assert r.loc[("COD", "undiluted"), "share_A_wins"] == 0.0 and r.loc[("COD", "undiluted"), "changed"]
    assert r.loc[("COD", "undiluted"), "verdict"] == "robust B"
    assert r.loc[("TS", "6%"), "share_A_wins"] == 1.0 and not r.loc[("TS", "6%"), "changed"]
    s = dsn.summary(res).set_index(["lever", "level"])
    assert s.loc[("COD", "undiluted"), "verdict_changes"] == 1 and s.loc[("COD", "undiluted"), "to robust B"] == 1
    assert s.loc[("W", "80%"), "verdict_changes"] == 0
    assert r.loc[("HRT_A", "50 d"), "share_A_wins"] == 1.0          # A at 50 d paired with B base


def test_stability_table():
    main = [_pt("food_waste", P, 180, 60, H=(30.0 if P == "A" else 50.0), sid=s) for P in "AB" for s in range(3)]
    sens = dsn.make_points(main)
    f = lambda D: D.assign(_pH=7.0, _TAN_gN_L=2.0, _NH3_free_gN_L=0.1)
    t = dsn.stability(f(_rows(sens, lambda p: 0.0)), f(_rows(main, lambda p: 0.0)))
    assert ("food_waste", "A", "COD", "undiluted") in t.index and ("food_waste", "B", "base", "") in t.index
    assert t.loc[("food_waste", "A", "COD", "undiluted"), "_pH min"] == 7.0

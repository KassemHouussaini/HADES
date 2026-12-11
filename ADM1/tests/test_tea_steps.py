"""Tests of tea_steps.py and the regret modes of design_choice (log F50)."""
import os
import sys

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import design_choice as dc  # noqa: E402
import tea_steps as ts  # noqa: E402
import techno_economics as te  # noqa: E402

# One main_v5-like row (food waste, A, 180 C, 60 min; values from a main_v5 point).
BASE = dict(feedstock="food_waste", context="ON", heat_config="all_ng", W=0.85, HRT=30.0,
            m_wet_per_FU=5207.86, m_dry_per_FU=1000.0, HC_dry_mass_kg=762.3, Y_char=76.23,
            MJ_hydrochar=11784.2, x_eps_HR=0.52, x_T_SEP_C=64.2, x_DRYER_SEC_TH_MJ_PER_KG=1.88,
            x_PRESS_KWH_PER_T_DS=20.0, heat_demand_htc_MJ=3560.0, heat_demand_dryer_MJ=512.4,
            heat_demand_ad_MJ=0.0, heat_shortfall_htc_MJ=0.0, heat_shortfall_dryer_MJ=0.0,
            heat_shortfall_ad_MJ=0.0, E_HTC_elec_kWh=1098.8, E_dryer_heat_kWh=142.3,
            biomethane_m3=52.2, PW_yield=5512.9, enduse_NOx_removed_kg=0.449, enduse_NOx_comb_kg=2.74,
            enduse_SO2_removed_kg=4.84)


def _D():
    rows = []
    for pw in ("A", "B"):
        for T in (180, 220):
            for s in range(3):
                r = dict(BASE, pathway=pw, T=T, RT=60, sample_id=s, GWP=-100.0 - T / 10 - (pw == "B") * 5 + s)
                if pw == "B":
                    r.update(HC_dry_mass_kg=255.8, Y_char=71.4, MJ_hydrochar=3366.6, biomethane_m3=336.7,
                             heat_demand_ad_MJ=967.8, PW_yield=2014.4)
                rows.append(r)
    return pd.DataFrame(rows)


def test_range_regret_negative_values():
    v = np.array([[-5.0, 1.0], [-2.0, 0.0], [3.0, 0.5]])
    r = dc._range_regret(v)
    assert r[0] == pytest.approx(1.0) and r[1] == pytest.approx(3 / 8) and r[2] == pytest.approx(1.0)


def test_relative_regret_default_unchanged():
    D = _D()
    P_old = dc.pareto_designs(D, ["GWP"])
    P_new = dc.pareto_designs(D, ["GWP"], regret="relative")
    assert np.allclose(P_old["rel_regret"], P_new["rel_regret"])


def test_add_cost_and_steps():
    D = _D()
    draws = te.cost_draws(D["sample_id"].unique())
    Dc = ts.add_cost(D, "medium", draws)
    assert Dc[ts.COST].notna().all() and (Dc[ts.GROSS] > 0).all()
    assert set(Dc.loc[Dc.pathway == "A", "missing"]) == {"A digester; upgrading"}
    for rg in ("relative", "range", "w0.2", "w0.5", "w0.8"):
        P, C = ts.step13b(Dc, ["GWP"], rg)
        assert len(C) == 2 and set(C["pathway"]) == {"A", "B"}
        S = ts.step13(Dc, C, ["GWP"])
        assert set(S["method"]) == {"GWP", ts.COST}
        assert S["share_A_wins"].between(0, 1).all()


def test_cost_rises_with_reactor_T_in_capital():
    D = _D()
    Dc = ts.add_cost(D, "medium")
    a = Dc[Dc.pathway == "A"].groupby("T")[ts.GROSS].mean()
    # 220 C: dearer reactor but less hydrochar; the gross cost must differ.
    assert a[180] != a[220]


def test_capacity_lowers_cost_per_FU():
    D = _D()
    small = ts.add_cost(D, "small")[ts.GROSS].mean()
    large = ts.add_cost(D, "large")[ts.GROSS].mean()
    assert large < small


def _three_designs():
    # The worked example of the 2026-12-11 explanation (log F53): cost 0/10/25 %
    # from the best (gross of the cheapest = 100), GWP 20/8/0 % from the best.
    rows = [dict(feedstock="f", context="ON", heat_config="all_ng", pathway="A", T=T, RT=60, W=0.85, HRT=30.0,
                 sample_id=0, GWP=g, **{ts.COST: c, ts.GROSS: 100.0})
            for T, c, g in ((180, 125.0, -100.0), (200, 110.0, -92.0), (220, 100.0, -80.0))]
    return pd.DataFrame(rows)


@pytest.mark.parametrize("method, T", [("w0.2", 180), ("w0.5", 200), ("w0.8", 220), ("relative", 200)])
def test_weighted_sum_moves_with_cost_weight(method, T):
    P, C = ts.step13b(_three_designs(), ["GWP"], method)
    assert C.loc[C.pathway == "A", "T"].item() == T


def test_weighted_scores_and_weights():
    w = ts.cost_weights("w0.2", ["a", "b"])
    assert w == {"a": 0.4, "b": 0.4, ts.COST: 0.2}
    P, _ = ts.step13b(_three_designs(), ["GWP"], "w0.5")
    assert np.allclose(P.sort_values("T")["rel_regret"], [0.125, 0.09, 0.10])
    with pytest.raises(ValueError):
        ts.cost_weights("w1.0", ["a"])

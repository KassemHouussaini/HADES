"""ash_correction: ash mass recovered from the stored boiler quantities (F36)."""
import os
import sys

import pandas as pd
import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import ash_correction as ashc  # noqa: E402

INV = {"C_char (%)": 55.0, "H_char (%)": 5.5, "O_char (%)": 25.0, "N_char (%)": 3.0,
       "S_char (%)": 0.3, "Ash_char (%)": 11.2, "HHV_char (MJ/kg)": 23.0}


def _row(hce, inv, m_dry, f=1.0):
    # a sweep row: boiler quantities per FU, all scaled by the same fu_factor (FU_ADDITIVE)
    q = hce.compute_enduse_quantities(inv, m_dry)
    return dict(MJ_hydrochar=q["MJ_hydrochar"] * f, HC_dry_mass_kg=m_dry * f,
                enduse_PM_comb_kg=q["PM_comb_kg"] * f,
                enduse_PM_removed_kg=max(0.0, q["PM_uncapped_kg"] - q["PM_comb_kg"]) * f), q["ash_kg"] * f


@pytest.mark.parametrize("ash", [0.5, 11.2, 35.0, 60.0])     # below and above the dust limit
def test_ash_kg_recovered(hce, ash):
    inv = dict(INV, **{"Ash_char (%)": ash})
    rows, truth = zip(*[_row(hce, inv, m, f) for m, f in ((120.0, 1.0), (300.0, 4.2))])
    got = ashc.ash_kg(pd.DataFrame(rows), hce)
    assert list(got) == pytest.approx(list(truth), rel=1e-12)


def test_ash_kg_no_hydrochar(hce):
    df = pd.DataFrame([dict(MJ_hydrochar=0.0, HC_dry_mass_kg=0.0, enduse_PM_comb_kg=0.0,
                            enduse_PM_removed_kg=0.0)])
    assert ashc.ash_kg(df, hce).iloc[0] == 0.0


def test_ash_kg_prefers_stored(hce):
    row, _ = _row(hce, INV, 100.0)
    df = pd.DataFrame([dict(row, enduse_ash_kg=7.0)])
    assert ashc.ash_kg(df, hce).iloc[0] == 7.0


def test_correct_shifts_total_and_group(hce):
    row, ash = _row(hce, INV, 100.0)
    grp = "Hydrochar combustion and ash disposal"
    df = pd.DataFrame([dict(row, **{"EQ": 10.0, f"EQ | {grp}": 3.0, "GWP": -5.0})])
    per_kg = pd.DataFrame([dict(method="EQ", delta_per_kg=-18.7), dict(method="GWP", delta_per_kg=0.01)]).set_index("method")
    out = ashc.correct(df, per_kg, hce, grp)
    assert out["EQ"].iloc[0] == pytest.approx(10.0 - 18.7 * ash)
    assert out[f"EQ | {grp}"].iloc[0] == pytest.approx(3.0 - 18.7 * ash)
    assert out["GWP"].iloc[0] == pytest.approx(-5.0 + 0.01 * ash)
    assert out["enduse_ash_kg"].iloc[0] == pytest.approx(ash)

"""Digester wall loss (heat_integration.digester_wall_loss, Metcalf & Eddy U x A x dT)."""
import pytest


def test_wall_loss_requires_dry_mass_per_fu(sb):
    with pytest.raises(TypeError):
        sb.hi.digester_wall_loss(3.0, 30)
    with pytest.raises(ValueError):
        sb.hi.digester_wall_loss(3.0, 30, dry_FU_kg=0)


def test_wall_loss_fraction_supports_f_loss_ad(sb):
    # 1 t food waste at 85 % moisture (150 kg DM per FU), 10 t DM/day plant, 30 d HRT.
    # Pathway B inflow at 8 % TS is 150 / 0.08 = 1.875 m3 per FU. The loss as a share
    # of the sensible heat from T_AMB_C to T_DIG_C must fall inside F_LOSS_AD_RANGE.
    hi = sb.hi
    m = 1.875
    wl = hi.digester_wall_loss(m, 30, dry_FU_kg=150.0, capacity_t_DM_per_day=10.0)
    frac = wl["Q_loss_MJ"] / (m * 1000 * 4.18e-3 * (hi.T_DIG_C - hi.T_AMB_C))
    lo, up = hi.F_LOSS_AD_RANGE
    assert lo <= frac <= up


def test_wall_loss_zero_volume(sb):
    wl = sb.hi.digester_wall_loss(0.0, 30, dry_FU_kg=150.0, capacity_t_DM_per_day=10.0)
    assert wl["Q_loss_MJ"] == 0.0


# --- U x A x dT in the heat balance (log F55) ---------------------------------
def _wall():
    return dict(V_in_m3=10.0, HRT_days=30.0, dry_kg=1000.0, capacity_t_DM_d=21.9)


def test_ad_duty_uses_wall_loss_when_given(sb):
    hi, w = sb.hi, _wall()
    d = hi.ad_duty(10000.0, wall=w)
    q = hi.digester_wall_loss(w["V_in_m3"], w["HRT_days"], dry_FU_kg=w["dry_kg"],
                              capacity_t_DM_per_day=w["capacity_t_DM_d"])["Q_loss_MJ"]
    assert d["Q_AD_loss_MJ"] == pytest.approx(q)
    # without `wall` the Paper 1 fraction is unchanged
    f = hi.ad_duty(10000.0)
    assert f["Q_AD_loss_MJ"] == pytest.approx(hi.F_LOSS_AD * 10000.0 * 4.18e-3 * (hi.T_DIG_C - hi.T_AMB_C))


def test_wall_loss_scaling_with_hrt_and_capacity(sb):
    # tank area ~ volume^(2/3): loss per tonne ~ HRT^(2/3) and capacity^(-1/3)
    hi = sb.hi
    q = lambda H, cap: hi.digester_wall_loss(10.0, H, dry_FU_kg=1000.0, capacity_t_DM_per_day=cap)["Q_loss_MJ"]
    assert q(50, 21.9) / q(30, 21.9) == pytest.approx((50 / 30) ** (2 / 3))
    assert q(30, 63.0) / q(30, 21.9) == pytest.approx((63.0 / 21.9) ** (-1 / 3))


def test_u_values_metcalf_table_13_35(sb):
    hi = sb.hi
    old = hi.U_AD_POS
    try:
        hi.U_AD_POS = 0.0
        assert hi.digester_U_values() == pytest.approx((0.6, 1.2, 1.7))      # M&E Table 13-35, low ends
        lo = hi.digester_wall_loss(10.0, 30, dry_FU_kg=1000.0, capacity_t_DM_per_day=21.9)["Q_loss_MJ"]
        hi.U_AD_POS = 1.0
        assert hi.digester_U_values() == pytest.approx((0.8, 1.6, 2.85))     # high ends (floor: moist earth)
        up = hi.digester_wall_loss(10.0, 30, dry_FU_kg=1000.0, capacity_t_DM_per_day=21.9)["Q_loss_MJ"]
        hi.U_AD_POS = 0.5
        assert hi.digester_U_values() == pytest.approx((0.7, 1.4, 2.275))
        assert lo < up
    finally:
        hi.U_AD_POS = old

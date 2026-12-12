"""Validation and unit tests of techno_economics.py (design note Sec. 10)."""
import math
import os
import sys

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import techno_economics as te  # noqa: E402


# --- IAPWS-IF97 saturation pressure: Table 35 check values [IF97] -----------
@pytest.mark.parametrize("T_K, p_MPa", [(300.0, 0.353658941e-2),
                                        (500.0, 0.263889776e1),
                                        (600.0, 0.123443146e2)])
def test_psat_if97_table35(T_K, p_MPa):
    assert te.p_sat_MPa(T_K - 273.15) == pytest.approx(p_MPa, rel=1e-8)


# --- Towler and Sinnott 2008, Example 6.2 -----------------------------------
def test_towler_example_6_2_wall_thickness():
    # Column: design pressure 1.1e6 N/m2, D 3.0 m, S 89 N/mm2, E 1.0:
    # t_w = 0.0187 m (eq. 13.41), before corrosion allowance.
    t = 1.1 * 3.0 / (2 * te.S_SS304_MPA * te.WELD_E - 1.2 * 1.1)
    assert t == pytest.approx(0.0187, abs=5e-5)
    # With the module (adds 2 mm corrosion allowance, Sec. 13.4.8).
    assert te.wall_thickness_m(1.1, 3.0) == pytest.approx(t + 0.002)


def test_towler_example_6_2_vessel_costs():
    # Shell 46,685 kg -> 370,000 USD; horizontal vessel 636 kg -> 12,000 USD.
    ce_col, ok = te.vessel_cost_usd2006(46685.0, "vertical")
    assert ok and ce_col == pytest.approx(370000.0, rel=0.01)
    ce_h, ok_h = te.vessel_cost_usd2006(636.0, "horizontal")
    assert ok_h and ce_h == pytest.approx(12000.0, rel=0.05)


def test_towler_example_6_2_factorial():
    # Exchangers, tank, pumps in CS converted to 304: (68,260)[3.74] = 255,300;
    # vessels priced in 304: (387,640)[3.2] = 1,240,500 (fluids column).
    f_cs_to_ss = te.isbl_factor(fm=1.3, priced_in_alloy=False, column="fluids")
    assert f_cs_to_ss == pytest.approx(3.74)
    assert 68260 * f_cs_to_ss == pytest.approx(255300, rel=1e-3)
    assert te.isbl_factor(fm=1.0, column="fluids") == pytest.approx(3.2)
    assert 387640 * 3.2 == pytest.approx(1240500, rel=1e-3)


def test_table_6_4_totals():
    # Fluids-solids: ISBL 3.2 x Ce, FCI = ISBL x 1.4 x 1.35 = 6.05 x Ce.
    assert te.isbl_factor(1.0) == pytest.approx(3.2)
    assert te.fci_factor() == pytest.approx(1.89)
    assert te.isbl_factor(1.0) * te.fci_factor() == pytest.approx(6.05, abs=0.01)


# --- Khoury et al. 2026 SI Table S6 from Medina-Martos et al. 2020 ----------
def _williams(c0, s0, s, cepci0, cepci, n=0.6):
    return c0 * (s / s0) ** n * cepci / cepci0


def test_khoury_s6_reactor():
    # 422,032 EUR at 54.24 t/d (CEPCI 617.0) -> 57.5 t/d, CEPCI 799.1: 566,040.
    assert _williams(422032, 54.24, 57.5, te.CEPCI_MM20, te.CEPCI_KH26) == pytest.approx(566040, rel=1e-3)


def test_escalate_matches_williams_ratio():
    # escalate() with the KH26 index reproduces the same ratio.
    c = te.escalate(1.0, te.CEPCI_MM20, "CAD", "Canada")
    assert c == pytest.approx(te.CEPCI_2025 / te.CEPCI_MM20)


# --- Lucian and Fiori 2017: annualisation ------------------------------------
def test_lucian_crf():
    assert 1773811 * te.crf(0.05, 10) == pytest.approx(229717, rel=1e-4)
    assert 832984 / 5317 == pytest.approx(157, abs=0.5)


# --- Sanscartier et al. 2012: Ontario AD curve --------------------------------
def test_sanscartier_25kt():
    # 25,000 t/yr; 1,000 m3/d = 78,000 t/yr (SI p. SI-21) -> ~22 M CAD 2009.
    c = te.sanscartier_plant_cad2009(25000 / 78)
    assert c == pytest.approx(22e6, rel=0.03)


# --- Behaviour ---------------------------------------------------------------
def test_reactor_cost_rises_with_T_and_RT():
    fu_h = te.fu_per_hour(21.9)
    base = te.htc_reactor(6667, fu_h, 60, 180)["isbl_cad"]
    assert te.htc_reactor(6667, fu_h, 240, 180)["isbl_cad"] > base
    assert te.htc_reactor(6667, fu_h, 60, 220)["isbl_cad"] > base


def test_reactor_design_pressure_lucian():
    # (23 + 10) x 1.5 bar at 220 C [LF17]: p_sat(220 C) = 2.32 MPa.
    assert te.design_pressure_MPa(220) == pytest.approx(1.5 * (2.3201 + 1.0), rel=1e-3)


def test_reactor_splits_large_volume():
    r = te.htc_reactor(10000, te.fu_per_hour(260), 240, 220)
    assert r["n_vessels"] > 1 and r["D_m"] <= te.D_MAX_M


def test_digester_volume_main_v5():
    # Every main_v5 B point: 10,000 kg slurry per FU -> 9.80 m3/FU.
    row = dict(m_wet_per_FU=5000.0, m_dry_per_FU=1000.0, HRT=30.0)
    d = te.digester_B_isbl(row, 21.9)
    assert d["V_AD_m3"] == pytest.approx(21.9 * 10000 / 1020 * 30)


def test_capital_per_FU_falls_with_capacity():
    small = te.annual_capital_per_FU(te.digester_isbl_cad(1000), 3.3)
    large = te.annual_capital_per_FU(te.digester_isbl_cad(1000 * 63 / 3.3), 63)
    assert large < small


def test_upgrading_reference_point():
    # 500 Nm3/h -> 723,517 EUR (2018, CEPCI 603.1, Italy) in 2025 CAD.
    exp = 723517 * 810.7 / 603.1 * 1.5782 * 1.00 / 1.14
    assert te.upgrading_isbl_cad(500) == pytest.approx(exp)


def test_seider_centrifuge():
    # Seider Table 16.32: 68,040 S^0.5 at CE 567; S = 4 ton/h -> 136,080 USD.
    c, ok = te.centrifuge_isbl_cad(4 * te.SHORT_TON_KG)
    exp = 136080 * 810.7 / 567 * 1.3978 * te.isbl_factor(1.3, priced_in_alloy=True)
    assert ok and c == pytest.approx(exp)
    # Below 2 ton/h: cost of the 2 ton/h machine (floor).
    small, ok_s = te.centrifuge_isbl_cad(100.0)
    two, _ = te.centrifuge_isbl_cad(2 * te.SHORT_TON_KG)
    assert not ok_s and small == pytest.approx(two)


def test_epa_sncr_nsr_example():
    # EPA SNCR worked example: NOx_in 0.46 lb/MMBtu, 35 % reduction -> NSR 1.22.
    nox_in, eta = 0.46, 0.35
    assert (2 * nox_in + 0.7) / nox_in * eta == pytest.approx(1.22, rel=0.02)


def test_epa_sncr_tci_formula():
    # 250 MMBtu/h (bottom of the EPA range), 50 lb/h NOx removed.
    Q, n = 250.0, 50.0
    exp = 1.3 * (220000 * 25 ** 0.42 + 320000 * 25 ** 0.33 * n ** 0.12) * 0.84
    assert te.sncr_tci_cad(Q, n) == pytest.approx(te.escalate(exp, 541.7, "USD"))


def test_rains_fabric_filter_example():
    # RAINS worked example: 30 MWth, v = 1.2 -> 15.3 EUR/kWth (1995);
    # the module uses v = 1, so (11.0 + 52.3/30) EUR/kWth.
    per_kw = te.fabric_filter_cad(30000) / te.escalate(30000, 381.1, "EUR", "Germany")
    assert per_kw == pytest.approx(11.0 + 52.3 / 30)
    assert per_kw * 1.2 == pytest.approx(15.3, abs=0.05)


def test_escalate_rejects_missing_index():
    with pytest.raises(ValueError):
        te.escalate(1.0, None, "EUR")


def test_htc_slurry_main_v5_rows():
    a = dict(pathway="A", W="0.85", m_wet_per_FU="5000", m_dry_per_FU="1000")
    assert te.htc_slurry_kg_per_FU(a) == pytest.approx(5000 * (0.2 / 0.15))
    b = dict(pathway="B", W="0.85", HC_dry_mass_kg="255.78", Y_char="71.39")
    assert te.htc_slurry_kg_per_FU(b) == pytest.approx(255.78 / 0.7139 / 0.15)


# --- Hydrochar heat at the province heat mix (log F52) ------------------------
def test_heat_mix_fuel_units():
    # EIA 16.88 USD/MMBtu -> CAD/GJ gross at 1.3978 CAD/USD, 1.055056 GJ/MMBtu.
    assert te.HEAT_MIX_FUEL_CAD_GJ[te._HFO] == pytest.approx(16.88 * 1.3978 / 1.055056)
    # The coal furnace of the mix is the hydrochar boiler of the LCA: same gross
    # fuel per MJ heat, 1 / 0.760.
    assert te.FUEL_GJ_PER_MJ_HEAT[te._COAL] * 1000 == pytest.approx(1 / te.ETA_HC_BOILER)


def test_heat_mix_price_bounds_and_missing_gas():
    for pr in ("QC", "ON", "AB", "BC", "NS", "NB", "MB", "SK"):
        g = te.GAS_CAD_GJ[pr]
        parts = [te.GJ_GAS_PER_MJ_HEAT * g] + [te.FUEL_GJ_PER_MJ_HEAT[k] * v
                                               for k, v in te.HEAT_MIX_FUEL_CAD_GJ.items()]
        assert min(parts) <= te.heat_mix_price_cad_per_MJ(pr, g) <= max(parts)
    for pr in ("PE", "NL", "YT"):
        assert math.isnan(te.heat_mix_price_cad_per_MJ(pr, None))


def test_borrowed_gas_price_no_network():
    # log F54: NL, PE take the ATL mean (NS, NB), YT takes BC.
    assert te.GAS_CAD_GJ["PE"] == pytest.approx((17.01 + 15.52) / 2) == te.GAS_CAD_GJ["NL"]
    assert te.GAS_CAD_GJ["YT"] == te.GAS_CAD_GJ["BC"]
    assert te.GAS_RANGE["NL"] == (12.93, 18.03)
    for pr in ("NL", "PE", "YT"):
        assert te.heat_mix_price_cad_per_MJ(pr, te.GAS_CAD_GJ[pr]) > 0

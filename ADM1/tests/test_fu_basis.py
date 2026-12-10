"""Functional unit basis and HTC water level (decision log F32), with the
mock background of engine_mock_run.py."""
import json
import os
import subprocess
import sys

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
ADM1_DIR = os.path.dirname(HERE)


@pytest.fixture(scope="module")
def res(tmp_path_factory):
    out = tmp_path_factory.mktemp("fu") / "fu.json"
    r = subprocess.run([sys.executable, os.path.join(HERE, "fu_mock_run.py"), ADM1_DIR, str(out)],
                       capture_output=True, text=True, timeout=1800)
    assert r.returncode == 0, r.stdout[-3000:] + r.stderr[-3000:]
    return json.load(open(out))


@pytest.mark.slow
@pytest.mark.parametrize("P", ["A", "B"])
def test_dry_is_wet_over_dry_fraction(res, P):
    # feed at 80 % moisture: 1 t dry = 5 t wet, so every per-FU quantity x 5
    for W in ("0.8", "0.9"):
        w, d = res[f"{P}_wet_{W}"], res[f"{P}_dry_{W}"]
        assert w["basis"] == "wet" and d["basis"] == "dry"
        assert w["m_wet"] == pytest.approx(1000.0) and w["m_dry"] == pytest.approx(200.0)
        assert d["m_wet"] == pytest.approx(5000.0) and d["m_dry"] == pytest.approx(1000.0)
        for k in ("CH4", "MJ_hydrochar", "total"):
            assert d[k] == pytest.approx(5.0 * w[k], rel=1e-6), (P, W, k)


@pytest.mark.slow
@pytest.mark.parametrize("P", ["A", "B"])
def test_sizing_keys_stored_and_consistent(res, P):
    # techno-economic sizing keys (decision log F40): present in every row,
    # amounts x 5 on the dry basis, intensive ones unchanged, and the digester
    # inflow consistent with the dilution water stored next to it
    intensive = {"T_feed_HTC_C", "T_prod1_C", "T_prod2_C", "MC_char_used"}
    for W in ("0.8", "0.9"):
        w, d = res[f"{P}_wet_{W}"], res[f"{P}_dry_{W}"]
        s = w["sizing"]
        for k, v in s.items():
            if P == "B" and k == "pw_COD_fed_kg":
                assert v is None
                continue
            assert v is not None, (P, k)
            f = 1.0 if k in intensive else 5.0
            assert d["sizing"][k] == pytest.approx(f * v, rel=1e-6, abs=1e-12), (P, W, k)
        assert s["HC_wet_yield"] >= w["HC_dry_yield"] > 0           # dryer evaporates water
        assert s["adm1_V_feed_m3"] > 0 and s["biogas_m3"] > 0
        if P == "A":
            # process water + dilution water; ADM1 volume: PW at 1.02 t/m3 + dilution
            assert s["m_AD_in_kg"] == pytest.approx(w["PW_yield"] + 1000.0 * s["dilution_water_PW_m3"], rel=1e-9)
            assert s["adm1_V_feed_m3"] == pytest.approx(w["PW_yield"] / 1020.0 + s["dilution_water_PW_m3"], rel=1e-9)
            assert s["m_cake_dewater_kg"] == 0.0 and s["dilution_water_AD_kg"] == 0.0
        else:
            # feed (1000 kg as received) + dilution water; ADM1 volume: slurry at 1.02 t/m3
            assert s["m_AD_in_kg"] == pytest.approx(1000.0 + s["dilution_water_AD_kg"], rel=1e-9)
            assert s["adm1_V_feed_m3"] == pytest.approx(s["m_AD_in_kg"] / 1020.0, rel=1e-9)
            assert s["m_cake_dewater_kg"] > 0 and s["dilution_water_PW_m3"] == 0.0


@pytest.mark.slow
def test_winner_unchanged_by_basis(res):
    for W in ("0.8", "0.9"):
        wet = res[f"A_wet_{W}"]["total"] < res[f"B_wet_{W}"]["total"]
        dry = res[f"A_dry_{W}"]["total"] < res[f"B_dry_{W}"]["total"]
        assert wet == dry


@pytest.mark.slow
def test_water_level_reaches_htc(res):
    # Pathway A, feed at 80 %: level 0.80 adds no water, level 0.90 adds water up to 90 %
    a80, a90 = res["A_wet_0.8"], res["A_wet_0.9"]
    assert a80["W"] == pytest.approx(0.80) and a90["W"] == pytest.approx(0.90)
    assert a80["m_eff"] == pytest.approx(1000.0, rel=1e-6)
    assert a90["m_eff"] == pytest.approx(200.0 / 0.10, rel=1e-6)
    assert a80["MJ_hydrochar"] != pytest.approx(a90["MJ_hydrochar"], rel=1e-9) or a80["CH4"] != pytest.approx(a90["CH4"], rel=1e-9)
    assert res["A_wet_0.8"]["C_char"] is not None

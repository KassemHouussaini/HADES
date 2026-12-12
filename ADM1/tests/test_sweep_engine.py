"""sweep_engine: designs, parameter mapping, ADM1 cache with cap replay, and
an end-to-end in-memory run on the mock background (slow)."""
import json, os, subprocess, sys, types
import numpy as np
import pytest
from conftest import _load

HERE = os.path.dirname(os.path.abspath(__file__))
ADM1_DIR = os.path.dirname(HERE)


@pytest.fixture(scope="module")
def se():
    sys.modules.setdefault("bw2calc", types.SimpleNamespace(LCA=object))
    return _load("p2_sweep_engine_test", "sweep_engine.py")


def test_morris_design_one_factor_per_step(se):
    k, r, levels = 5, 7, 4
    X, steps = se.morris_design(k, r, levels, seed=1)
    assert X.shape == (r * (k + 1), k)
    assert X.min() >= 0 and X.max() <= 1 + 1e-12
    delta = levels / (2 * (levels - 1))
    for row, (t, s, i, d) in enumerate(steps):
        if i is None:
            continue
        diff = X[row] - X[row - 1]
        assert np.count_nonzero(np.abs(diff) > 1e-12) == 1 and diff[i] == pytest.approx(d)
        assert abs(d) == pytest.approx(delta)
    moved = [sorted(i for (t, s, i, d) in steps if t == tt and i is not None) for tt in range(r)]
    assert all(m == list(range(k)) for m in moved)        # every factor moves once per trajectory


def test_morris_indices_linear_model(se):
    b = np.array([3.0, -1.0, 0.0, 0.5])
    X, steps = se.morris_design(4, 10, 4, seed=2)
    mi = se.morris_indices(X @ b, steps, ["a", "b", "c", "d"]).set_index("factor")
    for n, v in zip("abcd", b):
        assert mi.loc[n, "mu_star"] == pytest.approx(abs(v))
        assert mi.loc[n, "mu"] == pytest.approx(v)
        assert mi.loc[n, "sigma"] == pytest.approx(0.0, abs=1e-9)


def test_lhs_strata(se):
    U = se.lhs_design(20, 3, seed=0)
    for j in range(3):                                    # one point per stratum
        assert sorted((U[:, j] * 20).astype(int)) == list(range(20))


def test_map_sample_ranges(se, sb):
    core, hce = sb._adm1_core, sb.hce
    space = se.parameter_space(sb, hce, core)
    names = [s["name"] for s in space]
    assert set(sb.SWEEP_HI_PARAMS) - {"U_AD_POS"} <= set(names)   # U_AD_POS only with "ua" (F55)
    for u in (np.zeros(len(space)), np.ones(len(space))):
        prm, x = se.map_sample(u, space, "sewage_sludge", core)
        cls = core.PATHWAY_B_FEED_PARAMS["sewage_sludge"]
        end = 0 if u[0] == 0 else 1
        assert prm["b_feed_overrides"]["fD"] == pytest.approx(cls["fD_range"][end])
        assert prm["b_feed_overrides"]["f_sol"] == pytest.approx(cls["f_sol_range"][end])
        assert prm["pw_ch4_multiplier"] == pytest.approx(sb.PW_CH4_MULTIPLIER_RANGE[end])
        for k, r in sb.SWEEP_HI_PARAMS.items():
            if k == "U_AD_POS":                       # sampled only with ad_loss_method "ua" (F55)
                continue
            assert prm["hi_overrides"][k] == pytest.approx(getattr(sb.hi, r)[end])
    prm, _ = se.map_sample(np.ones(len(space)), space, "dairy_manure", core)
    assert prm["b_feed_overrides"]["f_sol"] == core.PATHWAY_B_FEED_PARAMS["dairy_manure"]["f_sol"]  # no range
    # methane multiplier on a log scale (C3b): symmetric as a ratio, geometric centre 1.0
    lo, hi = sb.PW_CH4_MULTIPLIER_RANGE
    assert lo * hi == pytest.approx(1.0, rel=1e-3) and sb.PW_CH4_MULTIPLIER_SCALE == "log"
    i = names.index("pw_ch4_multiplier")
    u = np.full(len(space), 0.5)
    prm, _ = se.map_sample(u, space, "food_waste", core)
    assert prm["pw_ch4_multiplier"] == pytest.approx(1.0, rel=1e-3)
    u[i] = 0.25
    m25 = se.map_sample(u, space, "food_waste", core)[0]["pw_ch4_multiplier"]
    u[i] = 0.75
    m75 = se.map_sample(u, space, "food_waste", core)[0]["pw_ch4_multiplier"]
    assert m25 * m75 == pytest.approx(1.0, rel=1e-3)          # x f and / f equally likely


def test_adm1_memo_replays_caps(se):
    calls = []
    core = types.SimpleNamespace(_caps=[])
    core.record_cap = lambda name, raw, used, kind="correlation": core._caps.append((name, raw, used, kind))

    def fake_run_adm1(substrate, **kw):
        calls.append(1)
        core.record_cap("x <= 1", 2.0, 1.0)
        return {"CH4": substrate["cod"] * 2, "arr": np.arange(3)}

    sb = types.SimpleNamespace(_adm1_core=core, run_adm1=fake_run_adm1)
    memo = se.Adm1Memo(sb).install()
    a = sb.run_adm1(substrate={"cod": 1.5}, mode="continuous")
    a["CH4"] = -1                                          # caller mutates its copy
    b = sb.run_adm1(substrate={"cod": 1.5}, mode="continuous")
    c = sb.run_adm1(substrate={"cod": 2.0}, mode="continuous")
    assert len(calls) == 2 and memo.hits == 1 and memo.misses == 2
    assert b["CH4"] == 3.0 and c["CH4"] == 4.0             # cache not corrupted by the caller
    assert [x[0] for x in core._caps] == ["x <= 1"] * 3    # cap replayed on the hit


@pytest.mark.slow
def test_engine_end_to_end_mock(tmp_path):
    out = tmp_path / "eng.json"
    r = subprocess.run([sys.executable, os.path.join(HERE, "engine_mock_run.py"), ADM1_DIR, str(out)],
                       capture_output=True, text=True, timeout=900)
    assert r.returncode == 0, r.stdout[-3000:] + r.stderr[-3000:]
    d = json.load(open(out))
    frozen = {"A": (1365.1333882001034, 5.215455352565214), "B": (583.2438796478383, 24.402600316096553)}   # after C3a, C2a
    wk = d.pop("worker")
    assert wk["status"] == ["ok", "done"] and wk["rows"] == 4 and not wk["err"]   # 2 contexts x 2 heat
    assert wk["fD"] == [0.8] * 4 and wk["x"] == [0.3] * 4
    for P, v in d.items():
        assert v["adm1_misses"] == 2 and v["adm1_hits"] == 6       # one spin-up + one run per point
        caps = {x["caps"] for x in v["runs"]}
        assert len(caps) == 1 and next(iter(caps))                  # same caps on cached builds
        for x in v["runs"]:
            assert x["MJ_hydrochar"] == pytest.approx(frozen[P][0], rel=1e-9)
            assert x["CH4"] == pytest.approx(frozen[P][1], rel=1e-6)
            assert x["total"] == pytest.approx(x["cat_sum"], rel=1e-12) and not x["missing"]
        own = [x for x in v["runs"] if x["heat"] == "own_biogas"][0]
        base = [x for x in v["runs"] if x["heat"] == "paper1"][0]
        assert own["biomethane"] < base["biomethane"]


def test_design_factors_set_point_keys(se, sb):
    space = se.parameter_space(sb, sb.hce, sb._adm1_core, include_design=True)
    assert [d["name"] for d in space[-4:]] == ["HRT", "target_moisture_HTC", "COD_target", "TS_target"]
    feeds = {"fw": dict(feedstock_type="food_waste", feed={})}
    pts = se.make_points(np.ones((1, len(space))), feeds, [180], [60], ["A", "B"], space, sb._adm1_core, "t")
    for p in pts:
        assert (p["HRT"], p["target_moisture_HTC"], p["COD_target"], p["TS_target"]) == (40.0, 0.90, 40.0, 0.12)
        assert "point" not in p["params"] and p["x"]["COD_target"] == 40.0
    assert len(se.parameter_space(sb, sb.hce, sb._adm1_core)) == len(space) - 4   # default: uncertainties only


def test_feed_moisture_within_class_range(se, sb):
    space = se.parameter_space(sb, sb.hce, sb._adm1_core, include_feed_moisture=True)
    assert space[-1]["name"] == "feed_WC"
    feeds = {"fw": dict(feedstock_type="food_waste", feed={"WC": 85.0}, WC_range=(74.0, 90.0)),
             "ss": dict(feedstock_type="sewage_sludge", feed={"WC": 78.0}, WC_range=(71.0, 85.0))}
    U = np.vstack([np.zeros(len(space)), np.ones(len(space))])
    pts = se.make_points(U, feeds, [180], [60], ["A"], space, sb._adm1_core, "t")
    got = {(p["sample_id"], p["feedstock_label"]): (p["feed"]["WC"], p["x"]["feed_WC"]) for p in pts}
    assert got[(0, "fw")] == (74.0, 74.0) and got[(1, "fw")] == (90.0, 90.0)
    assert got[(0, "ss")] == (71.0, 71.0) and got[(1, "ss")] == (85.0, 85.0)
    assert feeds["fw"]["feed"]["WC"] == 85.0                     # input dict not mutated


def test_make_points_hrt_grid_pathway_b_only():
    import importlib.util, os
    import numpy as np
    here = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    spec = importlib.util.spec_from_file_location("se_hrt", os.path.join(here, "sweep_engine.py"))
    se = importlib.util.module_from_spec(spec); spec.loader.exec_module(se)
    feeds = {"fw": dict(feedstock_type="food_waste", feed={"WC": 85.0})}
    from types import SimpleNamespace
    pts = se.make_points(np.zeros((2, 0)), feeds, [180], [60], ["A", "B"], [],
                         SimpleNamespace(PATHWAY_B_FEED_PARAMS={}), "t",
                         HRT_levels={"A": [30], "B": [20, 30, 40]})
    assert len(pts) == 2 * (1 + 3)
    assert sorted(p["HRT"] for p in pts if p["pathway"] == "B" and p["sample_id"] == 0) == [20, 30, 40]
    assert all(p["HRT"] == 30 for p in pts if p["pathway"] == "A")
    assert len({p["point_id"] for p in pts}) == len(pts)


def test_make_points_water_level_grid_main_v4(se):
    # main_v4 (F32): HTC water level gridded for both pathways, B HRT 30/40/50 d;
    # the level overrides any target_moisture_HTC passed in `extra`
    from types import SimpleNamespace
    feeds = {"fw": dict(feedstock_type="food_waste", feed={"WC": 80.0})}
    pts = se.make_points(np.zeros((2, 0)), feeds, se.MAIN_V4_T_LEVELS, se.MAIN_V4_RT_LEVELS, ["A", "B"], [],
                         SimpleNamespace(PATHWAY_B_FEED_PARAMS={}), "t",
                         extra={**se.MAIN_V4_FIXED_DESIGN, "target_moisture_HTC": 0.85},
                         HRT_levels=se.MAIN_V4_HRT_LEVELS, W_levels=se.DESIGN_SENSITIVITY_W_LEVELS)
    per_sample = 3 * 2 * 3 * (1 + 3)                 # T x RT x W x (A + 3 B HRT)
    assert len(pts) == 2 * per_sample
    assert {p["target_moisture_HTC"] for p in pts} == {0.80, 0.85, 0.90}
    assert {p["HRT"] for p in pts if p["pathway"] == "B"} == {30.0, 40.0, 50.0}
    assert all(p["fu_basis"] == "dry" and p["COD_target"] == 25.0 for p in pts)
    assert len({p["point_id"] for p in pts}) == len(pts)
    assert any(p["point_id"].endswith("_A_W80_HRT30") for p in pts)


def test_sizing_keys_in_rows_and_fu_scaling(se):
    # techno-economic sizing keys (decision log F40): part of every row, amounts
    # scaled by fu_factor like the other per-FU quantities, intensive ones not
    intensive = {"T_feed_HTC_C", "T_prod1_C", "T_prod2_C", "MC_char_used"}
    assert set(se.SIZING_KEYS) <= set(se.META_KEYS)
    assert len(se.META_KEYS) == len(set(se.META_KEYS))
    assert set(se.SIZING_KEYS) - intensive <= se.FU_ADDITIVE and not intensive & se.FU_ADDITIVE
    wt = {k: 2.0 for k in se.SIZING_KEYS}
    wt.update(fu_factor=5.0, pw_COD_fed_kg=None)
    pt = dict(point_id="p", pathway="B", feedstock_type="food_waste", T=180, RT=60)
    row = se.result_row(pt, "ON", "all_ng", wt, {}, {"m": {"c": 1.0}}, set(), {"m": "GWP"})
    for k in se.SIZING_KEYS:
        if k == "pw_COD_fed_kg":
            assert row[k] is None
        else:
            assert row[k] == (2.0 if k in intensive else 10.0), k


def test_parameter_space_ad_loss_method(se, sb):
    # log F55: "ua" samples U_AD_POS instead of F_LOSS_AD; the default is unchanged
    d = [s["name"] for s in se.parameter_space(sb, sb.hce, sb._adm1_core)]
    u = [s["name"] for s in se.parameter_space(sb, sb.hce, sb._adm1_core, ad_loss_method="ua")]
    assert "F_LOSS_AD" in d and "U_AD_POS" not in d
    assert "U_AD_POS" in u and "F_LOSS_AD" not in u and len(u) == len(d)
    assert se.MAIN_V6_HRT_LEVELS == {"A": [30], "B": [20, 30, 40, 50]}
    assert se.MAIN_V6_FIXED_DESIGN["ad_loss_method"] == "ua"

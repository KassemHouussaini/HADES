"""displaced_heat_correction (decision log F27): fuel classes, flue gas volume,
removal and corrected score on a mock dataset, credit rescaling."""
import os
import sys

import pandas as pd
import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import displaced_heat_correction as dhc


class Flow(dict):
    def __init__(self, name, cats=("air",)):
        super().__init__(name=name, categories=cats)
        self.key = ("biosphere3", name + "|" + "/".join(cats))


class Exc(dict):
    def __init__(self, inp, amount, typ):
        super().__init__(amount=amount, type=typ)
        self.input = inp


class Act(dict):
    def __init__(self, name, bio):
        super().__init__(name=name, location="RoW")
        self.key = ("ei", name)
        self._exc = [Exc(self, 1.0, "production")] + [Exc(Flow(n, c), a, "biosphere") for n, c, a in bio]

    def exchanges(self):
        return self._exc

    def biosphere(self):
        return [e for e in self._exc if e["type"] == "biosphere"]


def test_fuel_classes():
    assert dhc.fuel_of("heat production, at hard coal industrial furnace 1-10MW")[0] == "hard coal"
    assert dhc.fuel_of("heat production, at coal coke industrial furnace 1-10MW")[0] == "coal coke"
    assert dhc.fuel_of("heat production, heavy fuel oil, at industrial furnace 1MW")[0] == "heavy fuel oil"
    assert dhc.fuel_of("heat production, natural gas, at boiler modulating >100kW")[0] == "natural gas"
    assert dhc.fuel_of("heat and power co-generation, wood chips, 6667 kW, state-of-the-art 2014")[0] == "wood chips"
    with pytest.raises(KeyError):
        dhc.fuel_of("heat production, unknown fuel")


def test_flue_gas_volume_coal():
    # 0.105 kg CO2/MJ: 0.105/44.01 x 22.414 = 0.0535 Nm3 CO2, x 9780/1800 = 0.291 at 0 % O2,
    # x 20.9/14.9 = 0.408 Nm3/MJ at 6 % O2
    v = dhc.flue_gas_Nm3_per_MJ(0.105, "bituminous_coal", 6.0)
    assert v == pytest.approx(0.105 / 44.01 * 22.414 * 9780 / 1800 * 20.9 / 14.9)
    assert 0.35 < v < 0.45


def test_dataset_correction_removes_excess_and_charges_treatment():
    co2 = 0.105
    V = dhc.flue_gas_Nm3_per_MJ(co2, "bituminous_coal", 6.0)
    so2_lim, nox_lim = 400e-6 * V, 500e-6 * V
    act = Act("heat production, at hard coal industrial furnace 1-10MW", [
        ("Carbon dioxide, fossil", ("air",), co2),
        ("Sulfur dioxide", ("air", "urban"), 3 * so2_lim),          # 3x the limit, two compartments
        ("Sulfur dioxide", ("air", "low population"), 1 * so2_lim),
        ("Nitrogen oxides", ("air",), 0.5 * nox_lim),               # under the limit
        ("Sulfur dioxide", ("water",), 1.0),                        # not air: ignored
    ])
    cf = {"Sulfur dioxide": 2.0, "Nitrogen oxides": 5.0}
    sox, nox = object(), object()
    us = lambda a, m: 10.0 if a is sox else 20.0 if a is nox else 100.0
    cf_of = lambda key, m: cf.get(key[1].split("|")[0], 0.0)
    r = dhc.dataset_correction(act, sox, nox, {"GWP": ("m",)}, us, cf_of)
    assert r["SO2_mg_Nm3"] == pytest.approx(1600.0)
    removed = 3 * so2_lim                                           # 4x limit emitted, 1x allowed
    assert r["SO2_removed_kg_per_MJ"] == pytest.approx(removed)
    assert r["NOx_removed_kg_per_MJ"] == 0.0
    assert r["GWP | corrected"] == pytest.approx(100.0 - removed * 2.0 + removed * 10.0)


def test_correct_rescales_credit_and_total():
    tables = dict(mix=pd.DataFrame([dict(context="ON", method="GWP", ratio=0.8),
                                    dict(context="QC", method="GWP", ratio=1.0)]))
    df = pd.DataFrame(dict(context=["ON", "QC"], GWP=[-50.0, -20.0],
                           **{"GWP | " + dhc.CREDIT_CAT: [-100.0, -30.0]}))
    out = dhc.correct(df, tables, {"GWP": ("m",)})
    assert out["GWP | " + dhc.CREDIT_CAT].tolist() == pytest.approx([-80.0, -30.0])
    assert out["GWP"].tolist() == pytest.approx([-30.0, -20.0])


def test_check_credit():
    tables = dict(mix=pd.DataFrame([dict(context="ON", method="GWP", mix_score_ecoinvent=0.1)]))
    df = pd.DataFrame(dict(context=["ON"], MJ_hydrochar=[500.0], **{"GWP | " + dhc.CREDIT_CAT: [-50.0]}))
    assert dhc.check_credit(df, tables, {"GWP": ("m",)})["GWP"] == pytest.approx(0.0)
    df.loc[0, "GWP | " + dhc.CREDIT_CAT] = -60.0
    with pytest.raises(ValueError):
        dhc.check_credit(df, tables, {"GWP": ("m",)})


def test_apply_variant_scales_credit():
    variants = pd.DataFrame([dict(context="ON", method="GWP", ecoinvent=0.08, at_limits=0.08, marginal_ng=0.07, no_coke=0.06)])
    df = pd.DataFrame(dict(context=["ON"], GWP=[-40.0], **{"GWP | " + dhc.CREDIT_CAT: [-80.0]}))
    out = dhc.apply_variant(df, variants, {"GWP": ("m",)}, "no_coke")
    assert out["GWP | " + dhc.CREDIT_CAT].iloc[0] == pytest.approx(-60.0)
    assert out["GWP"].iloc[0] == pytest.approx(-20.0)

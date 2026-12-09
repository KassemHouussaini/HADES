"""contribution_breakdown (decision log F35): split of the hydrochar group,
method selection, design delta."""
import os
import sys

import types

import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
# lca_contributions imports Brightway at module level; only CATS and category are used here
for _m in ("bw2data", "bw2calc"):
    sys.modules.setdefault(_m, types.SimpleNamespace(LCA=None))
import contribution_breakdown as cb
import lca_contributions as lcc


class Inp(dict):
    pass


def _exc(name, typ):
    e = {"type": typ}
    e = type("E", (dict,), {})(e)
    e.input = Inp(name=name)
    return e


def test_fine_category_splits_hydrochar_group():
    cat = cb.fine_category(lcc)
    assert cat("waste_treatment_1kg", _exc("market for bottom ash, MSWI, biowaste", "technosphere")) == cb.ASH
    assert cat("waste_treatment_1kg", _exc("market for wood ash mixture, pure", "technosphere")) == cb.ASH  # main_v4 systems
    assert cat("heat_prod_hydrochar", _exc("Sulfur dioxide", "biosphere")) == cb.STACK
    assert cat("heat_prod_hydrochar", _exc("SOx retained, in hard coal flue gas desulfurisation", "technosphere")) == cb.FGT
    assert cat("qc_industrial_heat_mix", _exc("heat production, natural gas", "technosphere")) == lcc.CATS[6]
    cats = cb.fine_cats(lcc)
    assert lcc.CATS[4] not in cats and len(cats) == len(lcc.CATS) + 2


def test_subcategory_methods():
    ms = [("IW", "Ecosystem quality", "Total ecosystem quality"), ("IW", "Ecosystem quality", "Freshwater ecotoxicity, long term"),
          ("IW", "Human health", "Total human health"), ("IW", "Climate change", "x"), ("Other", "Ecosystem quality", "y")]
    out = cb.subcategory_methods(ms, "IW")
    assert set(out) == {"Ecosystem quality | Total ecosystem quality", "Ecosystem quality | Freshwater ecotoxicity, long term",
                        "Human health | Total human health"}


def test_design_delta_and_totals():
    rows = []
    for T, RT, v in ((180, 60, 10.0), (220, 240, 4.0)):
        for m, f in (("EQ | Total ecosystem quality", 1.0), ("EQ | Freshwater ecotoxicity, long term", 0.75),
                     ("EQ | Acidification", 0.25)):
            rows.append(dict(point_id=f"p{T}", pathway="A", feedstock="fw", T=T, RT=RT, HRT=30, context="ON",
                             heat_config="ng", method=m, category=cb.ASH, value=v * f))
    bk = pd.DataFrame(rows)
    assert cb.check_totals(bk) < 1e-12
    d = cb.design_delta(bk)
    assert d.loc[("A", "EQ | Freshwater ecotoxicity, long term"), cb.ASH] == -4.5
    assert ("A", "EQ | Total ecosystem quality") not in d.index

"""decision_figure (decision log F29): Wilson interval and tipping multiplier."""
import os
import sys

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import decision_figure as dfg


def test_wilson_contains_share():
    lo, hi = dfg.wilson(np.array([0, 5, 10]), np.array([10, 10, 10]))
    assert lo[0] == pytest.approx(0.0, abs=1e-12) and hi[2] == pytest.approx(1.0, abs=1e-12)
    assert lo[1] < 0.5 < hi[1]


def test_tipping_at_known_multiplier():
    rng = np.random.default_rng(0)
    m = np.exp(rng.uniform(np.log(1 / 1.72), np.log(1.72), 20000))
    t = pd.DataFrame(dict(feedstock="fw", context="ON", heat_config="all_ng", x_pw_ch4_multiplier=m,
                          A_better=m > 1.2))
    tip = dfg.tipping(dfg.curves(t, n_bins=16))
    assert tip["note"].iloc[0] == "A wins above"
    assert tip["tipping_multiplier"].iloc[0] == pytest.approx(1.2, rel=0.05)
    t["A_better"] = True
    assert dfg.tipping(dfg.curves(t))["note"].iloc[0] == "A always"

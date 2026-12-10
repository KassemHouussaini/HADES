"""driver_analysis (decision log F28) on synthetic pairs with a known driver."""
import os
import sys

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import driver_analysis as da


def _synthetic(n=200, seed=1):
    rng = np.random.default_rng(seed)
    df = pd.DataFrame(dict(feedstock="fw", sample_id=np.arange(n), pathway="A",
                           x_fD=rng.uniform(0.8, 0.9, n), x_eps_HR=rng.uniform(0.5, 0.6, n),
                           x_f_sol=0.44))                               # constant: dropped
    rows = []
    for T in (180, 240):
        for s in range(n):
            fD = df.loc[s, "x_fD"]
            amb = 100 * (fD - 0.85) + (0.3 if T == 240 else -0.3) + 0.05 * rng.standard_normal()
            rows.append(dict(feedstock="fw", context="ON", heat_config="all_ng", sample_id=s, T=T, RT=60,
                             HRT=30.0, A_minus_B=amb, A_better=amb < 0))
    return df, pd.DataFrame(rows)


def test_driver_found_with_sign():
    df, pairs = _synthetic()
    sens = da.sensitivity(df, pairs)
    top = sens.nsmallest(2, "rank")
    assert set(top["factor"]) == {"x_fD", "T"}
    assert (sens.set_index("factor").loc["x_fD", "spearman"] > 0.5)      # higher fD: A worse
    assert "x_f_sol" not in set(sens["factor"])                          # constant factor dropped
    assert sens["R2"].iloc[0] > 0.8


def test_rules_split_on_driver():
    df, pairs = _synthetic()
    out = da.contested_rules(df, pairs)
    (share, rules, acc), = out.values()
    assert 0.1 < share < 0.9 and acc > 0.85
    assert rules["rule"].str.contains("fD|HTC temperature").all()
    assert rules["share_A_wins"].max() > 0.9 and rules["share_A_wins"].min() < 0.1


def test_guide_rules_min_leaf_and_mechanistic_split():
    import numpy as np
    import pandas as pd
    import driver_analysis as da
    rng = np.random.default_rng(0)
    n = 100
    d = pd.DataFrame({"x_feed_WC": rng.uniform(70, 90, n), "x_comp_Ash_feed": rng.uniform(5, 25, n),
                      "x_comp_C_feed": rng.uniform(40, 50, n), "x_comp_N_feed": rng.uniform(2, 4, n),
                      "x_comp_S_feed": rng.uniform(0.1, 0.6, n)})
    d["A_better"] = d["x_feed_WC"] < 80                      # A wins on drier feed (mechanism: HTC heats the water)
    rules, s = da.guide_rules(d, da.GUIDE_ROUTINE)
    assert rules["n"].min() >= da.GUIDE_MIN_LEAF
    assert "feed moisture" in s["factors_used"] and "feed S" not in s["factors_used"]
    assert s["cv_acc"] > 0.9 and s["reliable"]
    d["A_better"] = rng.uniform(size=n) < 0.5                # noise: no reliable rule
    _, s2 = da.guide_rules(d, da.GUIDE_ROUTINE)
    assert not s2["reliable"]


def test_guide_rules_merge_same_factor():
    import numpy as np
    import pandas as pd
    import driver_analysis as da
    rng = np.random.default_rng(1)
    n = 100
    d = pd.DataFrame({"x_feed_WC": rng.uniform(70, 90, n), "x_comp_Ash_feed": rng.uniform(5, 25, n)})
    d["A_better"] = (d["x_feed_WC"] > 75) & (d["x_feed_WC"] < 82)
    rules, _ = da.guide_rules(d, da.GUIDE_ROUTINE)
    assert all(r.count("feed moisture") <= 1 for r in rules["rule"])

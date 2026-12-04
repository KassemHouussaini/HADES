"""design_choice (decision log F35): Pareto set, minimax relative regret,
A vs B at the compromise, verdict span over Pareto pairs."""
import os
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import design_choice as dc

LABS = ["GWP", "EQ"]


def _table():
    # one cell, two samples. A: design 180 best for GWP, 220 best for EQ; 200 dominated.
    # B: one design only.
    rows = []
    for s in (0, 1):
        for T, g, e in ((180, -100.0, 30.0), (200, -95.0, 31.0), (220, -96.0, 10.0)):
            rows.append(dict(pathway="A", sample_id=s, feedstock="fw", context="ON", heat_config="ng",
                             T=T, RT=60, W=0.85, HRT=30, GWP=g, EQ=e))
        rows.append(dict(pathway="B", sample_id=s, feedstock="fw", context="ON", heat_config="ng",
                         T=180, RT=60, W=0.85, HRT=50, GWP=-97.0 + s * 10, EQ=20.0))
    return pd.DataFrame(rows)


def test_pareto_and_compromise():
    P = dc.pareto_designs(_table(), LABS)
    a = P[P["pathway"] == "A"].set_index("T")
    assert a.loc[180, "pareto"] and a.loc[220, "pareto"] and not a.loc[200, "pareto"]
    # relative regret: 180 is 200 % worse on EQ; 220 is 4 % worse on GWP -> 220 chosen
    assert a.loc[180, "rel_regret"] == np.float64(2.0)
    assert abs(a.loc[220, "rel_regret"] - 0.04) < 1e-12
    c = dc.compromise(P)
    assert c[c["pathway"] == "A"]["T"].item() == 220


def test_share_and_span():
    D = _table()
    P = dc.pareto_designs(D, LABS)
    c = dc.compromise(P)
    # A at 220 (-96) vs B (-97, -87): A wins sample 1 only
    assert dc.share_at(D, c, "GWP").item() == 0.5
    span = dc.pareto_span(D, P, LABS).query("method == 'GWP'")
    # A at 180 (-100) wins both samples, A at 220 wins one: span 0.5 to 1.0
    assert span["min"].item() == 0.5 and span["max"].item() == 1.0
    assert bool(span["design_dependent"].item())

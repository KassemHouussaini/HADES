"""Original vs corrected HTC dataset: hydrochar yield accuracy when whole studies
are held out (decision log F33).

A single GroupKFold split is noisy (which studies land together changes the
score by several points), so the grouped CV is repeated 10 times with random
study-to-fold assignments (seeds 0-9) and the out-of-fold predictions are
averaged. Same tuned XGBoost as the surrogate (yield_parity.py).

Usage: python compare_datasets.py <corrected dataset.xlsx>   (run from this folder)
"""
import json, os, sys
import numpy as np, pandas as pd
from sklearn.metrics import r2_score
from xgboost import XGBRegressor
sys.path.insert(0, os.getcwd())
import yield_parity as yp
NEW = sys.argv[1]
params = json.load(open("htc_xgb_best_params.json"))[yp.TARGET]["params"]

def repeated(df, n_rep=10, k=5):
    X = df[yp.FEATURES].apply(pd.to_numeric, errors="coerce"); y = df[yp.TARGET].to_numpy(float)
    refs = df["Ref"].astype(str).to_numpy(); studies = np.unique(refs)
    preds = np.zeros((n_rep, len(df))); r2 = []
    for rep in range(n_rep):
        rng = np.random.default_rng(rep); fold_of = dict(zip(studies, rng.permutation(len(studies)) % k))
        f = np.array([fold_of[r] for r in refs])
        for i in range(k):
            m = XGBRegressor(tree_method="hist", n_jobs=4, random_state=0, **params).fit(X[f != i], y[f != i])
            preds[rep, f == i] = m.predict(X[f == i])
        r2.append(r2_score(y, preds[rep]))
    return np.array(r2), preds.mean(0)

out = {}
for name, path in (("original", "HTC_dataset_paper.xlsx"), ("corrected", NEW)):
    d = pd.read_excel(path, "data"); d = d[pd.to_numeric(d[yp.TARGET], errors="coerce").notna()].reset_index(drop=True)
    r2, p = repeated(d)
    d = d.assign(err=p - d[yp.TARGET].astype(float), cls=d["biomass"].map(yp.feed_class))
    out[name] = d
    print(f"{name}: rows {len(d)}, studies {d['Ref'].nunique()}, grouped R2 over 10 splits {r2.mean():.2f} ± {r2.std():.2f} (min {r2.min():.2f}, max {r2.max():.2f})")
    sse = (d.err ** 2).sum(); within = ((d.err - d.groupby('Ref').err.transform('mean')) ** 2).sum()
    print(f"   RMSE {np.sqrt((d.err**2).mean()):.1f}; share of error that is a per-study offset {1 - within/sse:.0%}")
    st = d.groupby("Ref").agg(n=("err", "size"), bias=("err", "mean"))
    big = st[st.n >= 5]; print(f"   studies with >= 5 points and |bias| >= 10: {(big.bias.abs() >= 10).sum()} of {len(big)}")
corrected = ["https://doi.org/10.1016/j.biortech.2022.127258", "https://doi.org/10.1016/j.chemosphere.2021.131313",
             "https://doi.org/10.1016/j.chemosphere.2019.05.066", "https://doi.org/10.1016/j.jenvman.2023.118612",
             "https://doi.org/10.1016/j.wasman.2019.04.005"]
rows = []
for r in corrected:
    o = out["original"][out["original"]["Ref"] == r]; c = out["corrected"][out["corrected"]["Ref"] == r]
    rows.append(dict(study=r.split("/")[-1], rows_before=len(o), rows_after=len(c),
                     bias_before=o.err.mean(), bias_after=(c.err.mean() if len(c) else np.nan)))
print("\nCorrected studies, mean bias averaged over 10 splits:\n", pd.DataFrame(rows).round(1).to_string(index=False))
cl = pd.DataFrame({k: v.groupby("cls").apply(lambda g: r2_score(g[yp.TARGET], g[yp.TARGET] + g.err)) for k, v in out.items()})
print("\nGrouped R2 by class (mean prediction over 10 splits):\n", cl.reindex(yp.CLASS_ORDER).round(2).to_string())

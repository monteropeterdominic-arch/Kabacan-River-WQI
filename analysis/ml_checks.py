"""What can 36 readings support? Permutation tests and learning curves.

Usage: python analysis/ml_checks.py data/readings_with_wqi.csv
Writes ml_permutation.csv and ml_learning_curve.csv.

Same set-up as ml_review.py (outer and inner leave-one-day-out). Two checks:
  1. Permutation test: the classes are shuffled between station-visits (all readings of
     one station on one day move together, because they share the same water), the nested
     validation is rerun, and the share of shuffles that score at least the real accuracy
     gives the p-value.
  2. Learning curve: train on k sampling days (every combination), test on each
     remaining day; mean accuracy per k shows whether more days still help.
Feature set A holds turbidity, which sets the WQI class almost alone, so its high
accuracy partly restates the WQI formula; feature set B (no turbidity) asks the
practical question: can cheap probe readings plus rain flag the class?
  3. WQI-threshold baseline: no learning at all. The turbidity values at which the WQI
     crosses 100, 200 and 300 are solved from the formula, with the other parameters at
     their training-day means, and used as class limits on the held-out day.
"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from itertools import combinations
import numpy as np
import pandas as pd
from sklearn.base import clone
from sklearn.model_selection import LeaveOneGroupOut, GridSearchCV
from sklearn.tree import DecisionTreeClassifier
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import accuracy_score

FA = ["pH", "turbidity", "TDS", "DO", "EC"]
FB = ["pH", "TDS", "DO", "EC", "temp", "rain_upper_mm_48h"]
MODELS = {
    "Decision Tree": (DecisionTreeClassifier(random_state=42, class_weight="balanced"),
                      {"max_depth": [1, 2, 3, None], "min_samples_leaf": [1, 3]}),
    "Random Forest": (RandomForestClassifier(n_estimators=60, random_state=42, class_weight="balanced"),
                      {"max_depth": [2, 3, None], "min_samples_leaf": [1, 3]}),
}


def nested_acc(est, grid, X, y, g):
    oof = np.empty(len(y), dtype=object)
    for tr, te in LeaveOneGroupOut().split(X, y, g):
        if len(np.unique(g[tr])) > 1:
            m = GridSearchCV(est, grid, cv=LeaveOneGroupOut(), scoring="accuracy").fit(X[tr], y[tr], groups=g[tr]).best_estimator_
        else:
            m = est.fit(X[tr], y[tr])
        oof[te] = m.predict(X[te])
    return accuracy_score(y, oof)


def shuffle_visits(y, visit, rng):
    """Give each visit the labels of another visit (recycled to its own number of readings)."""
    ids = np.unique(visit); new = y.copy()
    for a, b in zip(ids, rng.permutation(ids)):
        ia, src = np.where(visit == a)[0], y[visit == b]
        new[ia] = np.resize(src, len(ia))
    return new


def threshold_baseline(path):
    """Accuracy of class limits on turbidity solved from the WQI formula, leave-one-day-out."""
    import wqi_analysis as W
    d = pd.read_csv(path, parse_dates=["date"]); pred = pd.Series(index=d.index, dtype=object); cuts = []
    for day in d["date"].unique():
        te = d["date"] == day
        base = d.loc[~te, W.PARAMS].mean(); base["turbidity"] = 0.0
        slope = W.W["turbidity"] / 5 * 100
        c = [(x - W.wqi(base)) / slope for x in (100, 200, 300)]; cuts.append(c)
        pred[te] = [["Good", "Poor", "Very poor", "Unsuitable"][int(np.searchsorted(c, t))] for t in d.loc[te, "turbidity"]]
    ok = (pred == d["WQI_class"]).to_numpy(); day = d["date"].to_numpy(); u = np.unique(day); rng = np.random.default_rng(1)
    boot = [ok[np.concatenate([np.where(day == k)[0] for k in rng.choice(u, len(u))])].mean() for _ in range(4000)]
    lo, hi = np.percentile(boot, [2.5, 97.5])
    return pd.DataFrame([dict(model="WQI limits", set="-", correct=int(ok.sum()), acc=ok.mean(), boot_lo=lo, boot_hi=hi)]), np.array(cuts)


def run(path, n_perm=(("Decision Tree", 199), ("Random Forest", 99)), seed=3):
    d = pd.read_csv(path, parse_dates=["date"])
    y = d["WQI_class"].to_numpy(); g = d["date"].dt.strftime("%Y-%m-%d").to_numpy()
    visit = np.char.add(g.astype(str), d["station"].to_numpy(str)); n_perm = dict(n_perm)
    rng = np.random.default_rng(seed)
    perm_rows, lc_rows = [], []
    for fs, F in [("A", FA), ("B", FB)]:
        X = d[F].to_numpy(float)
        for name, (est, grid) in MODELS.items():
            real = nested_acc(est, grid, X, y, g)
            N = n_perm[name]; null = []
            for _ in range(N):
                yp = shuffle_visits(y, visit, rng); null.append(nested_acc(est, grid, X, yp, g))
            null = np.array(null)
            perm_rows.append(dict(set=fs, model=name, accuracy=real, null_mean=null.mean(),
                                  null_95=np.percentile(null, 95), p=(1 + (null >= real - 1e-9).sum()) / (N + 1), n_perm=N))
            days = np.unique(g)
            for k in range(1, len(days)):
                accs = []
                for tr_days in combinations(days, k):
                    tr = np.isin(g, tr_days); te = ~tr
                    if len(np.unique(y[tr])) < 2:
                        continue
                    m = clone(est).fit(X[tr], y[tr])   # default depth: too few days to tune
                    accs.append(accuracy_score(y[te], m.predict(X[te])))
                lc_rows.append(dict(set=fs, model=name, train_days=k, n_splits=len(accs),
                                    acc_mean=np.mean(accs) if accs else np.nan,
                                    acc_min=np.min(accs) if accs else np.nan, acc_max=np.max(accs) if accs else np.nan))
    return pd.DataFrame(perm_rows), pd.DataFrame(lc_rows)


if __name__ == "__main__":
    PATH = sys.argv[1] if len(sys.argv) > 1 else "data/readings_with_wqi.csv"
    th, cuts = threshold_baseline(PATH); th.to_csv("ml_threshold.csv", index=False)
    print(th.round(3).to_string(), "\ncut points (NTU) for WQI 100, 200, 300 by held-out day\n", cuts.round(1))
    p, lc = run(PATH)
    p.to_csv("ml_permutation.csv", index=False); lc.to_csv("ml_learning_curve.csv", index=False)
    print(p.round(3).to_string()); print(lc.round(3).to_string())

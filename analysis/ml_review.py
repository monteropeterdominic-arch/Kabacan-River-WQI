"""Nested grouped validation of the WQI-class models, with baselines and intervals.

Usage: python analysis/ml_review.py data/readings_with_wqi.csv
Outer loop: leave one sampling day out. Inner loop (tuning): leave one sampling
day out, run only on the training days. Accuracy intervals: bootstrap over whole
sampling days. Importance: each parameter is shuffled among the readings of the
held-out day and the loss of accuracy is averaged over the days (the class must
vary within a day for this to show anything).
"""

import sys, json
import numpy as np, pandas as pd
from scipy.stats import binomtest
from sklearn.model_selection import LeaveOneGroupOut, GridSearchCV
from sklearn.tree import DecisionTreeClassifier
from sklearn.ensemble import RandomForestClassifier
from sklearn.dummy import DummyClassifier
from sklearn.inspection import permutation_importance
from sklearn.metrics import (
    accuracy_score,
    f1_score,
    precision_score,
    recall_score,
    confusion_matrix,
)

d = pd.read_csv(
    sys.argv[1] if len(sys.argv) > 1 else "data/readings_with_wqi.csv",
    parse_dates=["date"],
)
y = d["WQI_class"].values
LABELS = [
    c for c in ["Excellent", "Good", "Poor", "Very poor", "Unsuitable"] if c in set(y)
]
FA = ["pH", "turbidity", "TDS", "DO", "EC"]
FB = ["pH", "TDS", "DO", "EC", "temp", "rain_upper_mm_48h"]
day = d["date"].dt.strftime("%Y-%m-%d").values
week = d["week"].values
GRID = {
    "Decision Tree": (
        DecisionTreeClassifier(random_state=42, class_weight="balanced"),
        {"max_depth": [1, 2, 3, None], "min_samples_leaf": [1, 3]},
    ),
    "Random Forest": (
        RandomForestClassifier(
            n_estimators=300, random_state=42, class_weight="balanced"
        ),
        {"max_depth": [2, 3, None], "min_samples_leaf": [1, 3]},
    ),
}


def nested(est, grid, X, groups, imp=None):
    oof = np.empty(len(y), dtype=object)
    for tr, te in LeaveOneGroupOut().split(X, y, groups):
        if grid and len(np.unique(groups[tr])) > 1:
            m = (
                GridSearchCV(est, grid, cv=LeaveOneGroupOut(), scoring="accuracy")
                .fit(X.iloc[tr], y[tr], groups=groups[tr])
                .best_estimator_
            )
        else:
            m = est.fit(X.iloc[tr], y[tr])
        oof[te] = m.predict(X.iloc[te])
        if imp is not None:
            p = permutation_importance(
                m, X.iloc[te], y[te], n_repeats=30, random_state=0, scoring="accuracy"
            )
            imp.append((len(te), p.importances_mean))
    return oof


def day_bootstrap(p, B=4000, seed=1):
    rng = np.random.default_rng(seed)
    days = np.unique(day)
    v = []
    for _ in range(B):
        idx = np.concatenate(
            [np.where(day == k)[0] for k in rng.choice(days, len(days))]
        )
        v.append(accuracy_score(y[idx], p[idx]))
    return np.percentile(v, [2.5, 97.5])


RUNS = [
    ("Majority class", "-", DummyClassifier(strategy="most_frequent"), None, FA),
    (
        "Turbidity only",
        "A",
        DecisionTreeClassifier(max_depth=2, random_state=42),
        None,
        ["turbidity"],
    ),
    ("Decision Tree", "A", *GRID["Decision Tree"], FA),
    ("Random Forest", "A", *GRID["Random Forest"], FA),
    ("Decision Tree", "B", *GRID["Decision Tree"], FB),
    ("Random Forest", "B", *GRID["Random Forest"], FB),
]

if __name__ == "__main__":
    rows, oofs, imps = [], {}, {}
    for name, fs, est, grid, F in RUNS:
        imp = [] if grid else None
        oof = nested(est, grid, d[F], day, imp)
        oofw = nested(est, grid, d[F], week)
        if imp:
            v = np.array([m for _, m in imp])
            w = [k for k, _ in imp]
            imps[f"{name}|{fs}"] = dict(
                mean=dict(zip(F, np.average(v, axis=0, weights=w).round(4))),
                per_day=v.round(4).tolist(),
            )
        lo, hi = day_bootstrap(oof)
        rows.append(
            dict(
                model=name,
                set=fs,
                correct=int((oof == y).sum()),
                acc=accuracy_score(y, oof),
                boot_lo=lo,
                boot_hi=hi,
                prec=precision_score(
                    y, oof, average="macro", labels=LABELS, zero_division=0
                ),
                rec=recall_score(
                    y, oof, average="macro", labels=LABELS, zero_division=0
                ),
                f1=f1_score(y, oof, average="macro", labels=LABELS, zero_division=0),
                acc_week=accuracy_score(y, oofw),
            )
        )
        oofs[f"{name}|{fs}"] = oof
    res = pd.DataFrame(rows)
    res.to_csv("ml_nested_results.csv", index=False)
    chance = float((pd.Series(y).value_counts(normalize=True) ** 2).sum())

    def mcnemar(a, b):
        ra, rb = oofs[a] == y, oofs[b] == y
        n01, n10 = int((ra & ~rb).sum()), int((~ra & rb).sum())
        return (
            n01,
            n10,
            (binomtest(min(n01, n10), n01 + n10, 0.5).pvalue if n01 + n10 else 1.0),
        )

    extra = dict(
        chance=chance,
        mcnemar={
            **{s: mcnemar(f"Decision Tree|{s}", f"Random Forest|{s}") for s in "AB"},
            "tree": mcnemar("Decision Tree|A", "Turbidity only|A"),
        },
        importance=imps,
        cm={
            k: confusion_matrix(y, v, labels=LABELS).tolist() for k, v in oofs.items()
        },
    )
    json.dump(extra, open("ml_nested_extra.json", "w"), indent=1, default=float)
    print(res.round(3).to_string())
    print("proportional-guess accuracy", round(chance, 3))

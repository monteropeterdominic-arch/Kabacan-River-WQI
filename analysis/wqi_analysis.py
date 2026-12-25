"""
WQI-Based Assessment and Machine Learning Classification of Water Source
Suitability in the Kabacan River - analysis script (Appendix E).

Input
  field_readings.csv : one row per reading (date, time, week, station, reading,
                       pH, EC, TDS, DO, turbidity, temp)
  rain_daily.csv     : date, rain_station_mm, rain_upper_mm, rain_catch_mean_mm
                       (Open-Meteo)

Design: 3 stations x 8 weeks x 5 readings per station per week, the 5 readings
spread over 3 consecutive days (morning and afternoon). Each reading has its
own WQI. The tests here use the readings, with week as a block; stats_visit.py
repeats them on the station-visits. The machine learning splits keep all
readings of one sampling day together, or, as a stricter check, of one week.
"""

import sys
import numpy as np
import pandas as pd
from scipy import stats
import statsmodels.formula.api as smf
from statsmodels.stats.anova import anova_lm
from statsmodels.stats.multicomp import pairwise_tukeyhsd
from sklearn.tree import DecisionTreeClassifier
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import LeaveOneGroupOut, GridSearchCV, cross_val_predict
from sklearn.metrics import accuracy_score, f1_score, confusion_matrix

# ------------------------------------------------------------ 1. WQI (Table 5)
S = {"pH": 8.5, "turbidity": 5.0, "TDS": 600.0, "DO": 5.0, "EC": 900.0}
V_IDEAL = {"pH": 7.0, "turbidity": 0.0, "TDS": 0.0, "DO": 14.6, "EC": 0.0}
_w = {k: 1.0 / v for k, v in S.items()}
W = {k: _w[k] / sum(_w.values()) for k in _w}
PARAMS = list(S)


def qi(p, v):
    return abs(v - V_IDEAL[p]) / abs(S[p] - V_IDEAL[p]) * 100


def wqi(row):
    return sum(W[p] * qi(p, row[p]) for p in PARAMS)


def wqi_class(x):
    if x <= 50:
        return "Excellent"
    if x <= 100:
        return "Good"
    if x <= 200:
        return "Poor"
    if x <= 300:
        return "Very poor"
    return "Unsuitable"


def suitability(x):
    return "Suitable" if x <= 100 else "Requires treatment"


# ------------------------------------------------------------ 2. data
def load(field_csv, rain_csv=None):
    d = pd.read_csv(field_csv, parse_dates=["date"])
    d["WQI"] = d.apply(wqi, axis=1)
    d["WQI_class"] = d["WQI"].map(wqi_class)
    d["suitability"] = d["WQI"].map(suitability)
    d["hour"] = d["time"].str.slice(0, 2).astype(int)
    d["period"] = np.where(d["hour"] < 12, "AM", "PM")
    if rain_csv:
        r = pd.read_csv(rain_csv, parse_dates=["date"]).sort_values("date")
        for c in ["rain_station_mm", "rain_upper_mm"]:
            r[c + "_48h"] = (
                r[c].rolling(2, min_periods=1).sum().shift(1)
            )  # 2 days before
            r[c + "_7d"] = r[c].rolling(7, min_periods=1).sum().shift(1)
        d = d.merge(r, on="date", how="left")
    week = d.groupby(["week", "station"], as_index=False)[PARAMS + ["temp"]].mean()
    week["n"] = d.groupby(["week", "station"]).size().values
    week["WQI"] = week.apply(wqi, axis=1)
    week["WQI_class"] = week["WQI"].map(wqi_class)
    return d, week


# ------------------------------------------------------------ 3. statistics
def describe(d):
    return (
        d.melt(id_vars="station", value_vars=PARAMS + ["temp", "WQI"])
        .groupby(["variable", "station"])["value"]
        .agg(["count", "mean", "std", "min", "max"])
        .round(3)
    )


def spatial_tests(d):
    rows = []
    for p in PARAMS + ["WQI"]:
        m = smf.ols(f"{p} ~ C(station) + C(week)", data=d).fit()
        a = anova_lm(m, typ=2)
        kw = stats.kruskal(*[g[p] for _, g in d.groupby("station")])
        rows.append(
            dict(
                parameter=p,
                F_station=a.loc["C(station)", "F"],
                p_station=a.loc["C(station)", "PR(>F)"],
                F_week=a.loc["C(week)", "F"],
                p_week=a.loc["C(week)", "PR(>F)"],
                shapiro_p=stats.shapiro(m.resid).pvalue,
                levene_p=stats.levene(
                    *[g[p] for _, g in d.groupby("station")]
                ).pvalue,
                kruskal_H=kw.statistic,
                kruskal_p=kw.pvalue,
            )
        )
    return pd.DataFrame(rows)


def tukey(d, p="WQI"):
    # week removed first, so the comparison is between stations within the same weeks
    resid = d[p] - d.groupby("week")[p].transform("mean")
    t = pairwise_tukeyhsd(resid, d["station"])
    pairs = ["S2 - S1", "S3 - S1", "S3 - S2"]
    return pd.DataFrame(dict(parameter=p, pair=pairs, diff=t.meandiffs, p=t.pvalues))


def correlations(d, cols):
    return d[cols].corr(method="spearman")


# ------------------------------------------------------------ 4. machine learning
# Target: the WQI class of each reading (Excellent ... Unsuitable). A binary
# "suitable / requires treatment" label was dropped because every reading so far
# exceeds WQI 100, which leaves a single class.
FEATURES = {
    "A (all five parameters)": ["pH", "turbidity", "TDS", "DO", "EC"],
    "B (no turbidity: probe + temperature + rain)": [
        "pH",
        "TDS",
        "DO",
        "EC",
        "temp",
        "rain_upper_mm_48h",
    ],
}
MODELS = {
    "Decision Tree": (
        DecisionTreeClassifier(random_state=42, class_weight="balanced"),
        {"max_depth": [2, 3, None], "min_samples_leaf": [1, 3]},
    ),
    "Random Forest": (
        RandomForestClassifier(
            n_estimators=300, random_state=42, class_weight="balanced"
        ),
        {"max_depth": [3, None], "min_samples_leaf": [1, 3]},
    ),
}


def machine_learning(d):
    """Every reading is predicted by a model that never saw its sampling day
    (leave-one-day-out). Leave-one-week-out is reported as the stricter check."""
    y = d["WQI_class"]
    labels = [
        c
        for c in ["Excellent", "Good", "Poor", "Very poor", "Unsuitable"]
        if c in set(y)
    ]
    rows, imp, oof_all, cms = [], {}, {}, {}
    for fs, feats in FEATURES.items():
        X = d[feats]
        for name, (est, grid) in MODELS.items():
            for split, g in [
                ("leave-one-day-out", d["date"]),
                ("leave-one-week-out", d["week"]),
            ]:
                cv = LeaveOneGroupOut()
                gs = GridSearchCV(est, grid, cv=cv, scoring="accuracy")
                gs.fit(X, y, groups=g)
                oof = cross_val_predict(gs.best_estimator_, X, y, groups=g, cv=cv)
                rows.append(
                    dict(
                        feature_set=fs,
                        model=name,
                        split=split,
                        n=len(y),
                        groups=g.nunique(),
                        accuracy=accuracy_score(y, oof),
                        macro_f1=f1_score(
                            y, oof, average="macro", labels=labels, zero_division=0
                        ),
                        best=str(gs.best_params_),
                    )
                )
                if split == "leave-one-day-out":
                    oof_all[(fs, name)] = oof
                    cms[(fs, name)] = pd.DataFrame(
                        confusion_matrix(y, oof, labels=labels),
                        index=labels,
                        columns=labels,
                    )
                    if name == "Random Forest":
                        imp[fs] = pd.Series(
                            gs.best_estimator_.fit(X, y).feature_importances_,
                            index=feats,
                        ).sort_values(ascending=False)
                    if name == "Decision Tree":
                        from sklearn.tree import export_text

                        imp[fs + " rules"] = export_text(
                            gs.best_estimator_.fit(X, y), feature_names=feats
                        )
    return pd.DataFrame(rows), imp, oof_all, cms


# ------------------------------------------------------------ 5. sensitivity
SCENARIOS = {
    "Turbidity +30%": {"turbidity": 1.30},
    "TDS +25%, EC +15%": {"TDS": 1.25, "EC": 1.15},
    "DO -20%": {"DO": 0.80},
}


def sensitivity(week):
    """Three scenarios, then one parameter at a time: tiers 1 and 3 are -20% and +20%
    of the station mean, or -0.5 and +0.5 unit for pH, which is a logarithmic scale.
    """
    base = week.groupby("station")[PARAMS].mean()
    before = base.apply(wqi, axis=1)
    cases = {
        name: base.assign(**{p: base[p] * f for p, f in ch.items()})
        for name, ch in SCENARIOS.items()
    }
    for p in PARAMS:
        low, high = (
            (base[p] - 0.5, base[p] + 0.5)
            if p == "pH"
            else (base[p] * 0.8, base[p] * 1.2)
        )
        cases[f"{p} tier 1"] = base.assign(**{p: low})
        cases[f"{p} tier 3"] = base.assign(**{p: high})
    rows = []
    for name, changed in cases.items():
        after = changed.apply(wqi, axis=1)
        for st in base.index:
            rows.append(
                dict(
                    case=name,
                    station=st,
                    base=before[st],
                    new=after[st],
                    change=after[st] - before[st],
                    change_pct=100 * (after[st] / before[st] - 1),
                    cls=f"{wqi_class(before[st])} -> {wqi_class(after[st])}",
                )
            )
    return pd.DataFrame(rows)


def turbidity_limit(week, target=100):
    """Turbidity (NTU) at which each station would reach the target WQI, with the
    other parameters unchanged."""
    base = week.groupby("station")[PARAMS].mean()
    rest = base.assign(turbidity=0.0).apply(wqi, axis=1)
    return (target - rest) / (W["turbidity"] / S["turbidity"] * 100)


if __name__ == "__main__":
    data, wk = load(*sys.argv[1:3])
    # readings_with_wqi.csv is the input of ml_review.py and ml_checks.py
    data.to_csv("readings_with_wqi.csv", index=False)
    wk.to_csv("station_week_WQI.csv", index=False)
    describe(data).to_csv("descriptive_statistics.csv")
    correlations(data, PARAMS + ["temp"]).to_csv("spearman.csv")
    spatial_tests(data).to_csv("spatial_tests.csv", index=False)
    pd.concat([tukey(data, p) for p in PARAMS + ["WQI"]]).to_csv(
        "tukey.csv", index=False
    )
    sensitivity(wk).to_csv("sensitivity.csv", index=False)
    turbidity_limit(wk).rename("NTU").to_csv("turbidity_limit.csv")
    res, imp, oof, cms = machine_learning(data)
    res.to_csv("ml_performance.csv", index=False)
    with open("tree_rules.txt", "w") as f:  # cut points of the tree
        f.write(imp["A (all five parameters) rules"])

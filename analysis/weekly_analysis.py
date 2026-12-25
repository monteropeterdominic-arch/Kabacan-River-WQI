"""Kabacan River WQI: the full PRELIMINARY analysis, rerun each time a week is added.

How to add a week
  1. Add the new rows to data/field_readings.csv (same columns; turb_source = field
     or lab).
  2. Add the new days to data/rain_daily.csv. They must reach the day before the last
     visit.
  3. Run analysis/weekly_analysis.py with three arguments: data/field_readings.csv
     data/rain_daily.csv results_weekly
Nothing in this file names a week, so nothing has to be edited.

The WQI formula, standards and weights come from wqi_analysis.py, so there is one
definition. Machine learning groups: all readings of one station in one week stay
together, either all in training or all in testing. Model settings are fixed in
advance (MODELS), not tuned, so that the two ways of splitting differ in the split
alone. A tuned check is reported beside them. A third, stricter split holds out a
whole week: stations sampled in the same week share the same flow, and rainfall has
one value per day, so both can give the class of a held-out station away.
"""

import os
import sys
import warnings
from itertools import combinations

import numpy as np
import pandas as pd
from sklearn.base import clone
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import accuracy_score, balanced_accuracy_score
from sklearn.model_selection import GridSearchCV, KFold, LeaveOneGroupOut
from sklearn.tree import DecisionTreeClassifier

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import wqi_analysis as W  # noqa: E402

ORDER = ["Excellent", "Good", "Poor", "Very poor", "Unsuitable"]
A = ["pH", "turbidity", "TDS", "DO", "EC"]
B = ["pH", "TDS", "DO", "EC", "temp", "rain_upper_mm_48h"]
C = ["pH", "TDS", "DO", "EC"]
warnings.filterwarnings("ignore", message="y_pred contains classes")
MODELS = {
    "Decision Tree": DecisionTreeClassifier(
        max_depth=3, class_weight="balanced", random_state=42
    ),
    "Random Forest": RandomForestClassifier(
        n_estimators=100, class_weight="balanced", random_state=42
    ),
}
GRIDS = {
    "Decision Tree": {"max_depth": [1, 2, 3, None], "min_samples_leaf": [1, 3]},
    "Random Forest": {"max_depth": [2, 3, None], "min_samples_leaf": [1, 3]},
}


# ---------------------------------------------------------------------- 1. data check
def check(d, rain):
    """Problems that would change or block the results. Prints them and carries on."""
    out = []
    for c, v in d[A + ["temp"]].isna().sum().items():
        if v:
            out.append(f"{v} blank value(s) in {c}")
    n = d.groupby(["week", "station"]).size().unstack(fill_value=0)
    for w, r in n.iterrows():
        if (r < 5).any():
            out.append(
                f"week {w}: " + ", ".join(f"{s} {k} of 5" for s, k in r.items())
            )
    for _, r in d[d["flag"].notna()].iterrows():
        out.append(
            f"open flag {r.date:%Y-%m-%d} {r.time} {r.station} "
            f"reading {r.reading}: {r.flag}"
        )
    if d.duplicated(["week", "station", "reading"]).any():
        out.append("a reading number is used twice in one station-week")
    need = d["date"].max() - pd.Timedelta(days=1)
    if rain["date"].max() < need or rain["date"].diff().dt.days.max() > 1:
        out.append(
            f"rain record is short or has gaps (needs every day to {need:%Y-%m-%d})"
        )
    if d["rain_upper_mm_48h"].isna().any():
        out.append("48-hour rain is missing for some visits")
    return out


# -------------------------------------------------------- 2. WQI per station and week
def turbidity_view(d, how):
    """all = every reading; field = field meter only (lab kept as a check);
    lab = lab where there is one."""
    if how == "all":
        return d
    e = d.copy()
    if how == "field":
        e.loc[e["turb_source"] != "field", "turbidity"] = np.nan
    else:
        has = e.groupby("week")["turb_source"].transform(lambda s: (s == "lab").any())
        e.loc[has & (e["turb_source"] != "lab"), "turbidity"] = np.nan
    return e


def station_week(d):
    m = d.groupby(["week", "station"], as_index=False)[
        W.PARAMS
    ].mean()  # a mean skips blanks
    m.insert(2, "n", d.groupby(["week", "station"]).size().values)
    m["WQI"] = m.apply(W.wqi, axis=1)
    m["cls"] = m["WQI"].map(W.wqi_class)
    return m


# ------------------------------------------------------------------------ 3. stations
def ranking(m, weeks=None):
    p = m.pivot(
        index="week", columns="station", values="WQI"
    ).dropna()  # weeks with every station
    return (p if weeks is None else p.loc[weeks]).mean()


# ---------------------------------------------------------------- 4. machine learning
def predict(est, X, y, splits):
    oof = np.empty(len(y), dtype=object)
    for tr, te in splits:
        oof[te] = clone(est).fit(X[tr], y[tr]).predict(X[te])
    return oof


def grouped(g):
    return list(LeaveOneGroupOut().split(g, groups=g))


def interval(ok, g, B=4000, seed=1):
    """95% interval of the accuracy, resampling whole station-weeks."""
    r = np.random.default_rng(seed)
    u = np.unique(g)
    k = np.array([ok[g == i].sum() for i in u])
    n = np.array([(g == i).sum() for i in u])
    j = r.integers(0, len(u), (B, len(u)))
    return np.percentile(k[j].sum(1) / n[j].sum(1), [2.5, 97.5])


def split_comparison(d, y, g, reps=30):
    """The same models under both splits. The random split uses as many folds as there
    are groups, so both train on the same share of the readings."""
    rows = []
    k = len(np.unique(g))
    wk = d["week"].to_numpy()
    for fs, F in [
        ("All five parameters", A),
        ("No turbidity: probes, temperature, rain", B),
        ("No turbidity: probes only", C),
    ]:
        X = d[F].to_numpy(float)
        for name, est in MODELS.items():
            rnd = [
                predict(
                    est, X, y, list(KFold(k, shuffle=True, random_state=s).split(X))
                )
                for s in range(reps)
            ]
            ra = np.array([accuracy_score(y, o) for o in rnd])
            o = predict(est, X, y, grouped(g))
            lo, hi = interval(o == y, g)
            t = np.empty(
                len(y), dtype=object
            )  # tuned inside the training groups only
            for tr, te in grouped(g):
                e = clone(est)
                if name == "Random Forest":
                    e.set_params(n_estimators=40)
                t[te] = (
                    GridSearchCV(e, GRIDS[name], cv=LeaveOneGroupOut(), n_jobs=2)
                    .fit(X[tr], y[tr], groups=g[tr])
                    .predict(X[te])
                )
            row = dict(
                features=fs,
                model=name,
                independent=ra.mean(),
                ind_min=ra.min(),
                ind_max=ra.max(),
                grouped=accuracy_score(y, o),
                lo=lo,
                hi=hi,
                grouped_correct=int((o == y).sum()),
                n=len(y),
                balanced_independent=np.mean(
                    [balanced_accuracy_score(y, q) for q in rnd]
                ),
                balanced_grouped=balanced_accuracy_score(y, o),
                grouped_tuned=accuracy_score(y, t),
            )
            row["drop"] = row["independent"] - row["grouped"]
            row["week_out"] = (
                accuracy_score(y, predict(est, X, y, grouped(wk)))
                if len(np.unique(wk)) > 2
                else np.nan
            )
            rows.append(row)
    return pd.DataFrame(rows)


def formula_limits(d, splits):
    """No learning: turbidity limits solved from the WQI formula, with the other
    parameters at their training means."""
    o = np.empty(len(d), dtype=object)
    slope = W.W["turbidity"] / W.S["turbidity"] * 100
    for tr, te in splits:
        base = d.iloc[tr][W.PARAMS].mean()
        base["turbidity"] = 0.0
        cut = [(x - W.wqi(base)) / slope for x in (50, 100, 200, 300)]
        o[te] = [ORDER[int(np.searchsorted(cut, t))] for t in d.iloc[te]["turbidity"]]
    return o


def baselines(d, y, g):
    rows = []
    wk = d["week"].to_numpy()
    for name in [
        "Always the most common class",
        "One rule on turbidity (2-level tree)",
        "Limits solved from the WQI formula",
    ]:
        res = {}
        for split, grp in [("grouped", g), ("week_out", wk)]:
            sp = grouped(grp)
            if name.startswith(
                "Always"
            ):  # counted over all readings, so it is generous
                v, c = np.unique(y, return_counts=True)
                o = np.full(len(y), v[c.argmax()], dtype=object)
            elif name.startswith("One"):
                o = predict(
                    DecisionTreeClassifier(max_depth=2, random_state=42),
                    d[["turbidity"]].to_numpy(float),
                    y,
                    sp,
                )
            else:
                o = formula_limits(d, sp)
            res[split] = accuracy_score(y, o)
            if split == "grouped":
                res["lo"], res["hi"] = interval(o == y, g)
                res["balanced_grouped"] = balanced_accuracy_score(y, o)
        rows.append(dict(baseline=name, **res))
    return pd.DataFrame(rows)


# --------------------------------------------------------- 5. two or three parameters
def shuffle_groups(y, g, r):
    """Give each station-week the classes of another station-week."""
    u = np.unique(g)
    new = y.copy()
    for a, b in zip(u, r.permutation(u)):
        new[g == a] = np.resize(y[g == b], (g == a).sum())
    return new


def subsets(d, y, g, n_perm=499):
    wk = d["week"].to_numpy()
    est = MODELS["Decision Tree"]
    sg, sw = grouped(g), grouped(wk)
    rows = []
    for k in (1, 2, 3):
        for F in combinations(A, k):
            X = d[list(F)].to_numpy(float)
            o = predict(est, X, y, sg)
            rows.append(
                dict(
                    parameters=" + ".join(F),
                    k=k,
                    turbidity="turbidity" in F,
                    grouped=accuracy_score(y, o),
                    balanced_grouped=balanced_accuracy_score(y, o),
                    week_out=accuracy_score(y, predict(est, X, y, sw)),
                )
            )
    t = pd.DataFrame(rows)
    # the best of several sets looks good by luck, so the shuffled runs also keep
    # their best set
    s = t[(t.k > 1) & ~t.turbidity]
    r = np.random.default_rng(5)
    null = []
    Xs = [d[p.split(" + ")].to_numpy(float) for p in s.parameters]
    for _ in range(n_perm):
        yp = shuffle_groups(y, g, r)
        null.append(max(accuracy_score(yp, predict(est, X, yp, sg)) for X in Xs))
    null = np.array(null)
    best = s.grouped.max()
    return t, dict(
        best=best,
        null_median=np.median(null),
        null_95=np.percentile(null, 95),
        p=(1 + (null >= best - 1e-9).sum()) / (n_perm + 1),
        n_perm=n_perm,
        null=null,
    )


# -------------------------------------------------------------------------------- run
def main(field, rain, out):
    os.makedirs(out, exist_ok=True)
    d, _ = W.load(field, rain)
    r = pd.read_csv(rain, parse_dates=["date"]).sort_values("date")
    print(
        f"PRELIMINARY: weeks {d.week.min()} to {d.week.max()}, {len(d)} readings, "
        f"{d.groupby(['week', 'station']).ngroups} station-weeks\n"
    )
    print("DATA CHECK")
    [print(" -", x) for x in check(d, r)]

    views = {h: station_week(turbidity_view(d, h)) for h in ("all", "field", "lab")}
    m = views["all"]
    m.to_csv(f"{out}/station_week.csv", index=False)
    print(
        "\nWQI PER STATION AND WEEK (all readings)\n",
        m.round(2).to_string(index=False),
    )
    rk = pd.DataFrame({h: ranking(v) for h, v in views.items()})
    weeks = sorted(m.week.unique())
    for w in weeks:
        if len(weeks) > 1:
            rk[f"without week {w}"] = ranking(m, [x for x in weeks if x != w])
    rk.T.to_csv(f"{out}/station_ranking.csv")
    print("\nSTATION MEAN WQI, lower is better\n", rk.T.round(1).to_string())
    t = pd.concat([v.assign(turbidity_used=h) for h, v in views.items()])
    t[t.week.isin(d.loc[d.turb_source == "lab", "week"].unique())].to_csv(
        f"{out}/turbidity_method.csv", index=False
    )
    print(
        "\nTURBIDITY METHOD, weeks with laboratory values\n",
        t[t.week.isin(d.loc[d.turb_source == "lab", "week"].unique())][
            ["turbidity_used", "week", "station", "turbidity", "WQI", "cls"]
        ]
        .round(2)
        .to_string(index=False),
    )

    y = d["WQI_class"].to_numpy()
    g = (d["week"].astype(str) + "_" + d["station"]).to_numpy()
    print("\nCLASSES\n", pd.crosstab(g, y).to_string())
    s = split_comparison(d, y, g)
    s.to_csv(f"{out}/ml_split_comparison.csv", index=False)
    print(
        "\nML: INDEPENDENT READINGS AGAINST STATION-WEEKS KEPT TOGETHER\n",
        s.round(3).T.to_string(),
    )
    b = baselines(d, y, g)
    b.to_csv(f"{out}/ml_baselines.csv", index=False)
    print("\nBASELINES\n", b.round(3).to_string(index=False))
    q, p = subsets(d, y, g)
    q.to_csv(f"{out}/ml_subsets.csv", index=False)
    pd.DataFrame({"best_accuracy_shuffled": p.pop("null")}).to_csv(
        f"{out}/ml_subsets_shuffled.csv", index=False
    )
    pd.DataFrame([p]).to_csv(f"{out}/ml_subsets_test.csv", index=False)
    print(
        "\nONE TO THREE PARAMETERS\n",
        q.sort_values(["k", "grouped"], ascending=[True, False])
        .round(3)
        .to_string(index=False),
    )
    print({k: round(float(v), 3) for k, v in p.items()})
    return d, views, s, b, q


if __name__ == "__main__":
    main(
        *(
            sys.argv[1:4]
            + ["data/field_readings.csv", "data/rain_daily.csv", "results_weekly"][
                len(sys.argv) - 1 :
            ]
        )
    )

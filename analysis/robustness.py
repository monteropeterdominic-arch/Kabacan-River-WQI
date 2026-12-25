"""How sure are the WQI classes and the station ranking?

Usage: python analysis/robustness.py data/field_readings.csv
Writes robust_station_week.csv, robust_station.csv, robust_rank.csv and
robust_leave_week.csv.

1. Sampling uncertainty: bootstrap the readings within each station-visit (week),
   recompute the WQI of the station-week means. 95% percentile intervals.
2. Measurement and weighting uncertainty (Monte Carlo): all readings are shifted
   together by a calibration error within the meter accuracy, and the five weights
   are each scaled by a factor drawn from 0.8-1.2 and renormalised. Reports how
   often each station keeps its class and its rank.
3. Leave one week out: the ranking of the station means without each week in turn.
None of the three covers the variation of weeks that were not sampled.

Turbidity uses the stated accuracy of the YAGO YY-1044 (+/-8%, Chapter 3). The
others are ASSUMED typical handheld-meter values (pH +/-0.02, EC and TDS +/-1%, DO
+/-0.2 mg/L) and should be replaced by the specifications of the meters used.
"""

import sys
import numpy as np
import pandas as pd

sys.path.insert(0, __file__.rsplit("/", 1)[0])
from wqi_analysis import S, V_IDEAL, PARAMS, wqi_class  # noqa: E402

ACC = {
    "pH": ("abs", 0.02),
    "EC": ("rel", 0.01),
    "TDS": ("rel", 0.01),
    "DO": ("abs", 0.2),
    "turbidity": ("turb", None),
}
CLASSES = ["Excellent", "Good", "Poor", "Very poor", "Unsuitable"]


def weights(scale=None):
    w = np.array([1.0 / S[p] for p in PARAMS])
    if scale is not None:
        w = w * scale
    return w / w.sum()


def wqi_vec(M, w):
    """M: (..., 5) parameter values in PARAMS order."""
    si = np.array([S[p] for p in PARAMS])
    vi = np.array([V_IDEAL[p] for p in PARAMS])
    q = np.abs(M - vi) / np.abs(si - vi) * 100
    return (q * w).sum(-1)


def perturb(X, u):
    """X: readings x 5 (PARAMS order). u: one draw per parameter in -1..1, shared by
    every reading, because a meter's accuracy limit is mostly a calibration offset,
    not noise that averages out.
    """
    Y = X.copy()
    for j, p in enumerate(PARAMS):
        kind, a = ACC[p]
        if kind == "abs":
            half = np.full(len(X), a)
        elif kind == "rel":
            half = a * np.abs(X[:, j])
        else:
            half = 0.08 * X[:, j]
        Y[:, j] = X[:, j] + u[j] * half
    return np.clip(Y, 0, None)


def run(path, B=5000, seed=7):
    d = pd.read_csv(path)
    rng = np.random.default_rng(seed)
    visits = [
        (w, s) for w in sorted(d.week.unique()) for s in sorted(d.station.unique())
    ]
    stations = sorted(d.station.unique())
    X = {
        v: d[(d.week == v[0]) & (d.station == v[1])][PARAMS].to_numpy(float)
        for v in visits
    }
    w0 = weights()

    # 1. bootstrap within visits
    boot = {v: np.empty(B) for v in visits}
    for b in range(B):
        for v in visits:
            idx = rng.integers(0, len(X[v]), len(X[v]))
            boot[v][b] = wqi_vec(X[v][idx].mean(0), w0)

    # 2. Monte Carlo over meter error and weights (plus the bootstrap draw)
    mc = {v: np.empty(B) for v in visits}
    for b in range(B):
        w = weights(rng.uniform(0.8, 1.2, len(PARAMS)))
        u = rng.uniform(-1, 1, len(PARAMS))
        for v in visits:
            idx = rng.integers(0, len(X[v]), len(X[v]))
            mc[v][b] = wqi_vec(perturb(X[v][idx], u).mean(0), w)

    rows = []
    for v in visits:
        point = wqi_vec(X[v].mean(0), w0)
        c0 = wqi_class(point)
        rows.append(
            dict(
                week=v[0],
                station=v[1],
                n=len(X[v]),
                WQI=point,
                cls=c0,
                boot_lo=np.percentile(boot[v], 2.5),
                boot_hi=np.percentile(boot[v], 97.5),
                mc_lo=np.percentile(mc[v], 2.5),
                mc_hi=np.percentile(mc[v], 97.5),
                keep_class_boot=np.mean([wqi_class(x) == c0 for x in boot[v]]),
                keep_class_mc=np.mean([wqi_class(x) == c0 for x in mc[v]]),
            )
        )
    sw = pd.DataFrame(rows)

    # station means over weeks (each week counts once) and rankings
    srows, ranks = [], []
    for name, draws in [("bootstrap", boot), ("monte_carlo", mc)]:
        M = np.stack(
            [
                np.mean([draws[(w, s)] for w in sorted(d.week.unique())], axis=0)
                for s in stations
            ],
            1,
        )
        order = (
            np.argsort(np.argsort(M, axis=1), axis=1) + 1
        )  # rank 1 = lowest WQI = most suitable
        for j, s in enumerate(stations):
            point = np.mean(
                [wqi_vec(X[(w, s)].mean(0), w0) for w in sorted(d.week.unique())]
            )
            srows.append(
                dict(
                    source=name,
                    station=s,
                    mean_WQI=point,
                    lo=np.percentile(M[:, j], 2.5),
                    hi=np.percentile(M[:, j], 97.5),
                    keep_class=np.mean(
                        [wqi_class(x) == wqi_class(point) for x in M[:, j]]
                    ),
                )
            )
            for r in (1, 2, 3):
                ranks.append(
                    dict(
                        source=name,
                        station=s,
                        rank=r,
                        share=np.mean(order[:, j] == r),
                    )
                )
    # 3. leave one week out: does the ranking hang on a single week?
    wk = sorted(d.week.unique())
    jk = []
    for left in wk:
        m = {
            s: np.mean([wqi_vec(X[(w, s)].mean(0), w0) for w in wk if w != left])
            for s in stations
        }
        o = sorted(m, key=m.get)
        jk.append(
            dict(
                left_out_week=left,
                **{f"WQI_{s}": m[s] for s in stations},
                order=" < ".join(o),
            )
        )
    return sw, pd.DataFrame(srows), pd.DataFrame(ranks), pd.DataFrame(jk)


if __name__ == "__main__":
    sw, st, rk, jk = run(
        sys.argv[1] if len(sys.argv) > 1 else "data/field_readings.csv"
    )
    sw.to_csv("robust_station_week.csv", index=False)
    st.to_csv("robust_station.csv", index=False)
    rk.to_csv("robust_rank.csv", index=False)
    jk.to_csv("robust_leave_week.csv", index=False)
    print(jk.round(1).to_string())
    print(sw.round(3).to_string())
    print(st.round(3).to_string())
    print(
        rk.pivot_table(index=["source", "station"], columns="rank", values="share")
        .round(3)
        .to_string()
    )

"""Station comparisons that respect the sampling design.

Usage: python analysis/stats_visit.py data/field_readings.csv
Writes stats_visit.csv and stats_day.csv.

The replicate readings of one station-visit share the same water and the same day,
so they are not independent samples. Two checks treat the visit as the unit:
  (a) linear mixed model on the readings: value ~ station + week, with a random
      intercept for each station-visit (statsmodels MixedLM, REML);
  (b) two-way ANOVA (station + week, no interaction) on the visit means, one per
      station and week, and a Friedman test of stations within weeks (each week is
      a block).
"""

import sys
import warnings
import numpy as np
import pandas as pd
import statsmodels.formula.api as smf
from statsmodels.stats.anova import anova_lm
from scipy import stats

sys.path.insert(0, __file__.rsplit("/", 1)[0])
from wqi_analysis import PARAMS, wqi  # noqa: E402


def run(path):
    d = pd.read_csv(path)
    d["WQI"] = d.apply(wqi, axis=1)
    d["visit"] = d.week.astype(str) + "_" + d.station
    m = d.groupby(["week", "station"], as_index=False)[PARAMS].mean()
    m["WQI"] = m.apply(wqi, axis=1)  # WQI of the visit means, as in the manuscript
    rows = []
    for p in PARAMS + ["WQI"]:
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            mm = smf.mixedlm(f"{p} ~ C(station) + C(week)", d, groups=d["visit"]).fit(
                reml=True
            )
            # Wald test that both station contrasts are zero
            names = [n for n in mm.params.index if n.startswith("C(station)")]
            R = np.zeros((len(names), len(mm.params)))
            for i, n in enumerate(names):
                R[i, list(mm.params.index).index(n)] = 1
            wt = mm.wald_test(R, scalar=True)
        a = anova_lm(smf.ols(f"{p} ~ C(station) + C(week)", data=m).fit(), typ=2)
        piv = m.pivot(index="week", columns="station", values=p)
        fr = stats.friedmanchisquare(*[piv[c] for c in piv.columns])
        vc = float(mm.cov_re.iloc[0, 0])
        rs = float(mm.scale)
        rows.append(
            dict(
                parameter=p,
                mixed_chi2=float(wt.statistic),
                mixed_p=float(wt.pvalue),
                visit_var_share=vc / (vc + rs) if vc + rs > 0 else np.nan,
                S2_minus_S1=float(mm.params.get("C(station)[T.S2]", np.nan)),
                S3_minus_S1=float(mm.params.get("C(station)[T.S3]", np.nan)),
                means_F=a.loc["C(station)", "F"],
                means_p=a.loc["C(station)", "PR(>F)"],
                friedman_chi2=fr.statistic,
                friedman_p=fr.pvalue,
            )
        )
    return pd.DataFrame(rows), m


def by_day(d):
    """Support only: the sampling day as the block, on the station-day means. Days of
    one week are not independent, so this does not replace the tests on the visits."""
    m = d.groupby(["date", "station"], as_index=False)[PARAMS].mean()
    m["WQI"] = m.apply(wqi, axis=1)
    a = anova_lm(smf.ols("WQI ~ C(station) + C(date)", m).fit(), typ=2)
    t = m.pivot(index="date", columns="station", values="WQI")
    return dict(
        station_days=len(m),
        days=len(t),
        days_S2_highest=int((t.idxmax(axis=1) == "S2").sum()),
        anova_p=a.loc["C(station)", "PR(>F)"],
        friedman_p=stats.friedmanchisquare(*[t[s] for s in t]).pvalue,
    )


if __name__ == "__main__":
    path = sys.argv[1] if len(sys.argv) > 1 else "data/field_readings.csv"
    res, m = run(path)
    res.to_csv("stats_visit.csv", index=False)
    pd.DataFrame([by_day(pd.read_csv(path))]).to_csv("stats_day.csv", index=False)
    print(res.round(4).to_string())

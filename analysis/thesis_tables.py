"""Every table of Chapter 4 as text, rebuilt from the data, so a new week only needs a rerun.

Usage: python analysis/thesis_tables.py <field_readings.csv> <rain_daily.csv> <results folder> [thesis_tables.json]
The results folder holds the outputs of ml_review.py, ml_checks.py, robustness.py and stats_visit.py
(ml_nested_results.csv, ml_nested_extra.json, ml_threshold.csv, robust_*.csv, stats_visit.csv).
Table numbers are those of the manuscript. Nothing here names a week.
"""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, pandas as pd
import statsmodels.formula.api as smf
from scipy import stats
from statsmodels.stats.anova import anova_lm
from statsmodels.stats.multicomp import pairwise_tukeyhsd
import wqi_analysis as W

SS = ["S1", "S2", "S3"]; ROLE = {"S1": "Upstream reference", "S2": "Proposed intake", "S3": "Downstream"}
V = [("pH", "pH"), ("turbidity", "Turbidity"), ("TDS", "TDS"), ("DO", "DO"), ("EC", "EC"), ("WQI", "WQI")]
pv = lambda p: "< 0.001" if p < 0.001 else f"{p:.3f}"
sg = lambda x, k=1: f"{x:+.{k}f}".replace("-", "−")
sc = lambda x, k=1: sg(x, 2 if abs(x) < 0.05 else k)  # a change under 0.05 is shown with two decimals, not as 0.0


def span(dates):
    """'Dec 9–10', or 'Dec 30–Jan 1' across a month end."""
    a, b = min(dates), max(dates); f = lambda x: f"{x:%b} {x.day}"
    return f(a) if a == b else f"{f(a)}–{b.day}" if a.month == b.month else f"{f(a)}–{f(b)}"


def limit_for(base, target):
    """Turbidity at which the WQI equals the target, the other parameters staying at their baseline."""
    b = base.copy(); b["turbidity"] = 0.0
    return (target - W.wqi(b)) / (W.W["turbidity"] / W.S["turbidity"] * 100)


def build(field, rain, out):
    d, wk = W.load(field, rain); R = pd.read_csv(rain, parse_dates=["date"]).set_index("date"); weeks = sorted(d.week.unique()); n = len(d); T = {}
    g = lambda w, s: d[(d.week == w) & (d.station == s)]; k = {(r.week, r.station): r for r in wk.itertuples()}
    T[7] = [["Week", "Date(s)", "Station", "n", "pH", "TDS (mg/L)", "DO (mg/L)", "EC (µS/cm)", "Water temp. (°C)", "48-h upper-catchment rain (mm)"]] + [
        [str(w), span(g(w, s).date), s, str(len(g(w, s))), f"{r.pH:.2f}", f"{r.TDS:.1f}", f"{r.DO:.2f}", f"{r.EC:.1f}", f"{r.temp:.1f}", f"{g(w, s).drop_duplicates('date').rain_upper_mm_48h.mean():.1f}"]
        for w in weeks for s in SS for r in [k[w, s]]]
    lab = lambda x: x[x.turb_source == "lab"].turbidity
    T[8] = [["Week", "Station", "n", "Mean (NTU)", "Range (NTU)", "Laboratory value (NTU)", "Times the 5-NTU limit"]] + [
        [str(w), s, str(len(x)), f"{x.turbidity.mean():.2f}", f"{x.turbidity.min():.1f}–{x.turbidity.max():.1f}", f"{lab(x).iloc[0]:.2f}" if len(lab(x)) else "—", f"{x.turbidity.mean() / 5:.1f}×"] for w in weeks for s in SS for x in [g(w, s)]]
    D9 = [("pH", "pH", 2, "6.5–8.5"), ("turbidity", "Turbidity (NTU)", 1, "≤ 5"), ("TDS", "TDS (mg/L)", 1, "≤ 600"), ("DO", "DO (mg/L)", 2, "≥ 5"), ("EC", "EC (µS/cm)", 1, "≤ 900*"), ("temp", "Water temp. (°C)", 1, "—")]
    T[9] = [["Parameter", "Station", "n", "Mean", "SD", "Min", "Max", "Standard"]] + [
        [t if s == "S1" else "", s, str(len(x)), *(f"{q:.{j}f}" for q in (x.mean(), x.std(), x.min(), x.max())), std if s == "S1" else ""] for p, t, j, std in D9 for s in SS for x in [d[d.station == s][p]]]
    cor = [("pH", "pH"), ("turbidity", "Turb."), ("TDS", "TDS"), ("DO", "DO"), ("EC", "EC"), ("temp", "Temp."), ("rain_upper_mm_48h", "Rain 48 h"), ("rain_upper_mm_7d", "Rain 7 d")]; T[10] = [[""] + [t for _, t in cor]]
    for i, (a, t) in enumerate(cor):
        row = [t]
        for j, (b, _) in enumerate(cor):
            if j > i: row.append(""); continue
            r = stats.spearmanr(d[a], d[b]); row.append("1" if i == j else f"{r.statistic:.2f}" + ("*" if r.pvalue < 0.05 and i < 6 else ""))
        T[10].append([c.replace("-0", "−0") for c in row])
    day0 = d.groupby("week").date.min(); one = pd.Timedelta(days=1); pre = {w: (day0[w] - 7 * one, day0[w] - one) for w in weeks}; pk = R.rain_upper_mm.idxmax()
    col = ["rain_station_mm", "rain_upper_mm", "rain_catch_mean_mm"]
    T[11] = [["Period", "Dates", "Stations, S2 grid point (mm)", "Upper catchment, 765–1,340 m (mm)", "Catchment mean, 6 points (mm)"]] + [
        [f"7 days before week {w}", span(pre[w])] + [f"{R.loc[pre[w][0]:pre[w][1], c].sum():.1f}" for c in col] for w in weeks] + [["Largest storm", span([pk])] + [f"{R.loc[pk, c]:.1f}" for c in col]]
    p = wk.pivot(index="week", columns="station", values="WQI"); mu = p.mean(); cl = W.wqi_class; allw = range(1, 9)
    T[12] = [["Station"] + [f"Week {w}" for w in allw]] + [[s] + [f"{p.loc[w, s]:.1f} ({cl(p.loc[w, s])})" if w in p.index else "" for w in allw] for s in SS]
    T[13] = [["Station", "Mean WQI", "SD", "Weekly range", "Class of mean", "Readings above WQI 100"]] + [
        [s, f"{mu[s]:.1f}", f"{p[s].std():.1f}", f"{p[s].min():.1f}–{p[s].max():.1f}", cl(mu[s]), f"{100 * (d[d.station == s].WQI > 100).mean():.0f}%"] for s in SS]
    T[14] = [["Rank", "Station", "Mean WQI", "Class", "Role"]] + [[str(i + 1), s, f"{mu[s]:.1f}", cl(mu[s]), ROLE[s]] for i, s in enumerate(mu.sort_values().index)]
    sw = pd.read_csv(f"{out}/robust_station_week.csv"); st = pd.read_csv(f"{out}/robust_station.csv").set_index(["source", "station"]); f0 = lambda a, b: f"{a:.0f}–{b:.0f}"
    T[15] = [["Station", "Week", "WQI", "95% interval, readings", "95% interval, meter and weights", "Class", "Class kept (% of draws)"]] + [
        [s, str(r.week), f"{r.WQI:.1f}", f0(r.boot_lo, r.boot_hi), f0(r.mc_lo, r.mc_hi), r.cls, f"{100 * r.keep_class_mc:.0f}"] for s in SS for r in sw[sw.station == s].itertuples()] + [
        [s, "Mean", f"{b.mean_WQI:.1f}", f0(b.lo, b.hi), f0(m.lo, m.hi), cl(b.mean_WQI), f"{100 * m.keep_class:.0f}"] for s in SS for b, m in [(st.loc[("bootstrap", s)], st.loc[("monte_carlo", s)])]]
    T[16], T[17], T[18], T[19], T[20] = [["Parameter", "W", "p-value", "Interpretation"]], [["Parameter", "F", "p-value", "Interpretation"]], [["Parameter", "Source", "df", "SS", "F", "p-value"]], [["Parameter", "H", "df", "p-value", "Interpretation"]], [["Parameter", "S2 − S1 (p)", "S3 − S1 (p)", "S3 − S2 (p)"]]
    anova = {}
    for c, t in V:
        m = smf.ols(f"{c} ~ C(station) + C(week)", data=d).fit(); a = anova_lm(m, typ=2); anova[c] = a.loc["C(station)", "PR(>F)"]; G = [x[c] for _, x in d.groupby("station")]
        q = stats.shapiro(m.resid); T[16].append([t, f"{q.statistic:.3f}", pv(q.pvalue), "Normal" if q.pvalue >= 0.05 else "Not normal"])
        q = stats.levene(*G); T[17].append([t, f"{q.statistic:.2f}", pv(q.pvalue), "Equal" if q.pvalue >= 0.05 else "Unequal"])
        T[18] += [[t, "Station", "2", f"{a.sum_sq.iloc[0]:.2f}", f"{a.F.iloc[0]:.2f}", pv(a.iloc[0, 3])], ["", "Week", f"{a.df.iloc[1]:.0f}", f"{a.sum_sq.iloc[1]:.2f}", f"{a.F.iloc[1]:.2f}", pv(a.iloc[1, 3])], ["", "Residual", f"{a.df.iloc[2]:.0f}", f"{a.sum_sq.iloc[2]:.2f}", "", ""]]
        q = stats.kruskal(*G); T[19].append([t, f"{q.statistic:.2f}", "2", pv(q.pvalue), "Significant" if q.pvalue < 0.05 else "Not significant"])
        u = pairwise_tukeyhsd(d[c] - d.groupby("week")[c].transform("mean"), d["station"]); z = {(a_, b_): (df, pp) for (a_, b_), df, pp in zip([("S1", "S2"), ("S1", "S3"), ("S2", "S3")], u.meandiffs, u.pvalues)}
        T[20].append([t] + [f"{sg(z[x][0], 2)} ({pv(z[x][1])})" for x in [("S1", "S2"), ("S1", "S3"), ("S2", "S3")]])
    sv = pd.read_csv(f"{out}/stats_visit.csv").set_index("parameter")
    T[21] = [["Parameter", "Readings, ANOVA (Table 18)", "Visits, mixed model", "Visits, ANOVA on means", "Visits, Friedman", "Difference supported"]] + [
        [t, pv(anova[c]), pv(r.mixed_p), pv(r.means_p), pv(r.friedman_p), "Yes" if max(r.mixed_p, r.means_p) < 0.05 / 6 else "Possible, not confirmed" if max(r.mixed_p, r.means_p) < 0.05 else "No"] for c, t in V for r in [sv.loc[c]]]
    K = [c for c in ["Excellent", "Good", "Poor", "Very poor", "Unsuitable"] if c in set(d.WQI_class)]
    T[22] = [["Week", "Station"] + K + ["Readings"]] + [[str(w), s] + [str((g(w, s).WQI_class == c).sum()) for c in K] + [str(len(g(w, s)))] for w in weeks for s in SS]
    ex = json.load(open(f"{out}/ml_nested_extra.json")); res = pd.read_csv(f"{out}/ml_nested_results.csv"); th = pd.read_csv(f"{out}/ml_threshold.csv").iloc[0]
    for q, m in [(23, "Decision Tree|A"), (24, "Random Forest|A")]: T[q] = [["Actual \\ Predicted"] + K] + [[c] + [str(x) for x in r] for c, r in zip(K, ex["cm"][m])]
    N = {"Majority class": "Majority-class baseline", "Turbidity only": "Turbidity-only tree (2 splits)"}
    row = lambda r: ["–" if r.model == "Majority class" else "Turb." if r.model == "Turbidity only" else r.set, N.get(r.model, r.model), str(int(r.correct)), f"{r.acc:.2f} ({r.boot_lo:.2f}–{r.boot_hi:.2f})", f"{r.prec:.2f}", f"{r.rec:.2f}", f"{r.f1:.2f}", f"{r.acc_week:.2f}"]
    T[25] = [["Set", "Model", f"Correct of {n}", "Accuracy (95% interval)", "Macro precision", "Macro recall", "Macro F1", "Accuracy, leave-one-week-out"]] + [row(r) for r in res.itertuples()]
    T[25].insert(3, ["–", "Class limits from the WQI formula (no learning)", str(int(th.correct)), f"{th.acc:.2f} ({th.boot_lo:.2f}–{th.boot_hi:.2f})", f"{th.prec:.2f}", f"{th.rec:.2f}", f"{th.f1:.2f}", f"{th.acc_week:.2f}"] if "prec" in th else None)
    say = lambda a, b, p_: "Identical predictions" if a + b == 0 else "Significant" if p_ < 0.05 else "Not significant"; mc = dict(ex["mcnemar"])
    T[26] = [["Comparison", "First right, second wrong", "Second right, first wrong", "p-value", "Interpretation"]] + [[t, str(mc[q][0]), str(mc[q][1]), pv(mc[q][2]), say(*mc[q])] for t, q in [("Decision Tree vs Random Forest, set A", "A"), ("Decision Tree vs Random Forest, set B", "B"), ("Decision Tree (set A) vs turbidity-only tree", "tree")] if q in mc]
    ac = {(r.model, r.set): r.acc for r in res.itertuples()}; a0 = ac["Decision Tree", "A"]
    T[27] = [["Inputs given to the Decision Tree", "Accuracy", "Change from all five parameters"], ["All five parameters (set A)", f"{a0:.2f}", "–"], ["Turbidity only", f"{ac['Turbidity only', 'A']:.2f}", sg(ac["Turbidity only", "A"] - a0, 2)], ["All except turbidity, plus temperature and rain (set B)", f"{ac['Decision Tree', 'B']:.2f}", sg(ac["Decision Tree", "B"] - a0, 2)]]
    B = wk.groupby("station")[W.PARAMS].mean(); w0 = B.apply(W.wqi, axis=1)
    T[28] = [["Station", "pH", "Turbidity (NTU)", "TDS (mg/L)", "DO (mg/L)", "EC (µS/cm)", "WQI", "Class"]] + [[s, f"{r.pH:.2f}", f"{r.turbidity:.2f}", f"{r.TDS:.1f}", f"{r.DO:.2f}", f"{r.EC:.1f}", f"{w0[s]:.1f}", cl(w0[s])] for s in SS for r in [B.loc[s]]]
    def moved(f=None, add=None):
        M = B.copy()
        for c, x in (f or {}).items(): M[c] *= x
        for c, x in (add or {}).items(): M[c] += x
        return M.apply(W.wqi, axis=1)
    for q, f in [(29, {"turbidity": 1.3}), (30, {"TDS": 1.25, "EC": 1.15}), (31, {"DO": 0.8})]:
        x = moved(f); T[q] = [["Station", "Baseline WQI", "Scenario WQI", "Change", "Change (%)", "Class change"]] + [[s, f"{w0[s]:.1f}", f"{x[s]:.1f}", sc(x[s] - w0[s]), sc(100 * (x[s] / w0[s] - 1)) + "%", f"{cl(w0[s])} → {cl(x[s])}"] for s in SS]
    for q, c in [(32, "pH"), (33, "turbidity"), (34, "TDS"), (35, "DO"), (36, "EC")]:
        lo, hi = (moved(add={c: -0.5}), moved(add={c: 0.5})) if c == "pH" else (moved({c: 0.8}), moved({c: 1.2}))
        T[q] = [["Station", "Tier 1 WQI", "Tier 2 (baseline)", "Tier 3 WQI", "Change (T1 / T3)", "Class (T1 / T2 / T3)"]] + [[s, f"{lo[s]:.1f}", f"{w0[s]:.1f}", f"{hi[s]:.1f}", f"{sc(lo[s] - w0[s])} / {sc(hi[s] - w0[s])}", f"{cl(lo[s])} / {cl(w0[s])} / {cl(hi[s])}"] for s in SS]
    T[37] = [["Station", "Mean WQI", "Class", "Mean turbidity (NTU)", "Turbidity for WQI ≤ 100 (NTU)", "Main limiting parameter", "Indicated treatment"]] + [[s, f"{w0[s]:.1f}", cl(w0[s]), f"{B.loc[s, 'turbidity']:.2f}", f"{limit_for(B.loc[s], 100):.1f}", "Turbidity", "Coagulation, sedimentation, and filtration, then disinfection"] for s in SS]
    return {str(q): [r for r in v if r] for q, v in sorted(T.items())}


if __name__ == "__main__":
    a = sys.argv[1:]; T = build(*a[:3]); json.dump(T, open(a[3] if len(a) > 3 else "thesis_tables.json", "w"), ensure_ascii=False, indent=1); print(len(T), "tables")

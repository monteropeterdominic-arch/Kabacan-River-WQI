"""Result charts of Chapter 4. Usage: python analysis/result_figures.py <folder with robust_*.csv, ml_permutation.csv, ml_learning_curve.csv> figures"""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import matplotlib.pyplot as plt, matplotlib.dates as mdates
import numpy as np, pandas as pd
from figstyle import *
import wqi_analysis as W

HERE = os.path.dirname(os.path.abspath(__file__)); DATA = os.path.join(HERE, "..", "data")
d, wk = W.load(os.path.join(DATA, "field_readings.csv"), os.path.join(DATA, "rain_daily.csv")); SS = ["S1", "S2", "S3"]; OFF = {"S1": -0.26, "S2": 0, "S3": 0.26}
WK = sorted(d.week.unique()); NW = len(WK); NAME = ["", "One", "Two", "Three", "Four", "Five", "Six", "Seven", "Eight"][NW]


def when(w):
    a, b = d[d.week == w].date.min(), d[d.week == w].date.max()
    return f"{a.day} {a:%b}" if a == b else f"{a.day}–{b.day} {b:%b}" if a.month == b.month else f"{a.day} {a:%b}–{b.day} {b:%b}"


XT = [f"Week {w}\n{when(w)}" for w in WK]


def style(ax, grid="y"):
    [s.set_linewidth(0.6) for s in ax.spines.values()]; ax.tick_params(width=0.6, length=2.5, labelsize=7.5, direction="in", top=False, right=False); ax.set_axisbelow(True)


def letter(ax, s, dx=-0.02, dy=1.04, t=""):
    ax.text(dx, dy, s, transform=ax.transAxes, fontsize=9, weight="bold", ha="right", va="bottom"); ax.set_title(t, fontsize=8, pad=4)


def handles(ax=None):
    return [plt.Line2D([], [], color=STATION[s][0], marker=STATION[s][1], ls="", ms=6, label=f"{s} {ROLE[s]}") for s in SS]


def readings():
    base_rc(); fig, axs = plt.subplots(2, 3, figsize=(5.8, 4.1)); fig.subplots_adjust(left=0.085, right=0.995, top=0.96, bottom=0.14, wspace=0.42, hspace=0.26)
    P = [("turbidity", "Turbidity (NTU)", (0, 42), 5, "limit 5"), ("DO", "Dissolved oxygen (mg/L)", (4.4, 7.0), 5, "minimum 5"), ("pH", "pH", (6.3, 8.7), (6.5, 8.5), None),
         ("TDS", "TDS (mg/L)", (0, 720), 600, "limit 600"), ("EC", "EC (µS/cm)", (0, 1080), 900, "adopted limit 900"), ("WQI", "Water Quality Index", (0, 380), None, None)]
    rng = np.random.default_rng(1)
    for ax, (p, t, yl, lim, lab), L in zip(axs.flat, P, "abcdef"):
        style(ax); letter(ax, L, -0.2, 1.0); ax.set_ylabel(t, fontsize=8, labelpad=2); ax.set_ylim(*yl); ax.set_xlim(0.5, NW + 0.62)
        if p == "WQI":
            for a, b, k in [(0, 100, None), (100, 200, "Poor"), (200, 300, "Very poor"), (300, 380, "Unsuitable")]:
                if k: ax.axhspan(a, b, color=CLASS[k], alpha=0.28, lw=0, zorder=0)
            for x, y, k, ha in [(2, 140, "Poor", "center"), (0.55, 250, "Very\npoor", "left"), (0.55, 345, "Unsuitable", "left")]: ax.text(x, y, k, fontsize=7, va="center", ha=ha, color=INK)
            ax.grid(False)
        elif isinstance(lim, tuple):
            ax.axhspan(*lim, color=CLASS["Good"], alpha=0.25, lw=0, zorder=0); ax.text(0.56, 8.2, "standard 6.5–8.5", fontsize=7, va="center")
        else:
            ax.axhline(lim, color=CLASS["Unsuitable"], lw=1.1, ls=(0, (5, 2)), zorder=1)
        if lab: 
            y = {"turbidity": 5, "DO": 5, "TDS": 600, "EC": 900}[p]; ax.text(NW + 0.6 if p != "DO" else 0.56, y + (yl[1] - yl[0]) * (0.025 if p != "DO" else -0.03), lab if p != "turbidity" else "", fontsize=7, va="bottom" if p != "DO" else "top", ha="right" if p != "DO" else "left", color="#8A2C22")
        for s in SS:
            c, m = STATION[s]
            for w in WK:
                v = d[(d.week == w) & (d.station == s)][p].to_numpy(); x = w + OFF[s]
                ax.plot(x + np.linspace(-0.07, 0.07, len(v)), v, m, ms=3, mfc=c, mec="none", alpha=0.6, zorder=3); ax.plot([x - 0.11, x + 0.11], [v.mean() if p != "WQI" else wk[(wk.week == w) & (wk.station == s)].WQI.iloc[0]] * 2, color=c, lw=2, zorder=4)
        ax.set_xticks(WK, [f"Wk {w}" for w in WK] if NW < 6 else WK)
        if p == "EC": ax.set_yticks([0, 200, 400, 600, 800])
    axs[0, 0].text(1.62, 6.9, "limit 5", fontsize=7, color="#8A2C22", ha="left", va="center")
    h = handles() + [plt.Line2D([], [], color=INK, lw=2, label="Weekly mean")]
    fig.legend(handles=h, loc="lower center", ncol=4, fontsize=7.5, frameon=False, columnspacing=1.2, handletextpad=0.4, bbox_to_anchor=(0.52, 0.0)); return fig


def climate():
    m = json.load(open(os.path.join(DATA, "nasa_power_kabacan.json")))["monthly"]; v = np.array([m[str(i)] for i in range(1, 13)]); x = np.arange(12); base_rc()
    fig, (a, b) = plt.subplots(2, 1, figsize=(5.8, 3.5), sharex=True, height_ratios=[2.6, 1]); fig.subplots_adjust(left=0.1, right=0.985, top=0.93, bottom=0.08, hspace=0.1)
    style(a); style(b); wet = [4, 5, 6, 8, 9]; a.bar(x, v[:, 0], width=0.72, color=["#4C78A8" if 4 <= i <= 9 else ("#F2B872" if 1 <= i <= 3 else "#BFBFBF") for i in x], ec="black", lw=0.5, zorder=2); a.errorbar(x, v[:, 0], v[:, 1], fmt="none", ecolor="black", elinewidth=0.7, capsize=2.5, zorder=3)
    a.set_ylabel("Rainfall (mm month⁻¹)", fontsize=8); a.set_ylim(0, 430); letter(a, "a", -0.075, 1.02, ""); a.legend(handles=[plt.Rectangle((0, 0), 1, 1, fc=c, label=l) for c, l in [("#4C78A8", "May–October"), ("#F2B872", "February–April"), ("#BFBFBF", "Other months")]], ncol=3, fontsize=7.5, frameon=False, loc="upper left", bbox_to_anchor=(0, 1.02), handlelength=1.2, columnspacing=1.2)
    b.plot(x, v[:, 2], "o-", color="black", lw=1.6, ms=4.5, mec="white", mew=0.7); b.set_ylim(23, 27); b.set_yticks([23, 24, 25, 26, 27]); b.set_ylabel("Temperature (°C)", fontsize=8); letter(b, "b", -0.075, 1.04, ""); b.set_xticks(x, list("JFMAMJJASOND")); return fig


def rain():
    base_rc(); r = pd.read_csv(os.path.join(DATA, "rain_daily.csv"), parse_dates=["date"]); fig, (a, b) = plt.subplots(2, 1, figsize=(5.8, 3.9), sharex=True, height_ratios=[1, 1.15]); fig.subplots_adjust(left=0.1, right=0.985, top=0.93, bottom=0.17, hspace=0.1)
    style(a); a.bar(r.date, r.rain_upper_mm, width=0.75, color="#9ECAE1", ec="black", lw=0.4, zorder=2, label="Upper catchment"); a.plot(r.date, r.rain_station_mm, "D", ms=3.6, mfc="white", mec="black", mew=1, zorder=3, label="Stations")
    a.set_ylabel("Rainfall (mm d⁻¹)", fontsize=8); a.set_ylim(0, 52); letter(a, "a", -0.075, 1.03, ""); a.legend(fontsize=7.5, frameon=False, loc="upper left", ncol=2, handletextpad=0.4)
    pk = r.loc[r.rain_upper_mm.idxmax()]; a.annotate(f"{pk.rain_upper_mm:.0f} mm, 3 Dec", (pk.date, pk.rain_upper_mm), (pk.date + pd.Timedelta(days=1.2), 45), fontsize=7.5, va="center", arrowprops=dict(arrowstyle="-", lw=0.7, color=INK))
    style(b); letter(b, "b", -0.075, 1.03, ""); b.axhline(5, color=CLASS["Unsuitable"], lw=1.1, ls=(0, (5, 2))); b.text(r.date.min(), 5.8, "PNSDW limit, 5 NTU", fontsize=7.5, color="#8A2C22", va="bottom")
    for s in SS:
        c, m = STATION[s]; g = d[d.station == s]; b.plot(g.date + pd.to_timedelta({"S1": -7, "S2": 0, "S3": 7}[s], "h"), g.turbidity, m, ms=4.6, mfc=c, mec="white", mew=0.5, zorder=3)
    b.set_ylabel("Turbidity (NTU)", fontsize=8); b.set_ylim(0, 42); b.xaxis.set_major_locator(mdates.DayLocator(interval=5)); b.xaxis.set_major_formatter(mdates.DateFormatter("%-d %b"))
    b.set_xlim(r.date.min() - pd.Timedelta(hours=16), max(r.date.max(), d.date.max()) + pd.Timedelta(hours=16)); fig.legend(handles=handles(), loc="lower center", ncol=3, fontsize=7.5, frameon=False, bbox_to_anchor=(0.54, 0), handletextpad=0.3); return fig


def contributions():
    base_rc(); h = 0.75 + 0.75 * NW; fig, ax = plt.subplots(figsize=(5.8, h)); fig.subplots_adjust(left=0.16, right=0.97, top=1 - 0.3 / h, bottom=0.45 / h); style(ax, "x")
    y = 0; yt = []; q = {p: wk.apply(lambda r: W.W[p] * W.qi(p, r[p]), axis=1) for p in W.PARAMS}
    C = [("turbidity", "Turbidity", "#B07D4F", None), ("DO", "Dissolved oxygen", "#4C78A8", None), ("rest", "pH, TDS, and EC", "#BFBFBF", None)]
    q["rest"] = q["pH"] + q["TDS"] + q["EC"]; pos = []; XM = 1.09 * max(wk.WQI.max(), 320)
    for w in WK:
        for s in SS:
            i = wk[(wk.week == w) & (wk.station == s)].index[0]; left = 0
            for k, _, c, _ in C:
                ax.barh(y, q[k][i], left=left, color=c, height=0.74, zorder=2, ec="black", lw=0.5); left += q[k][i]
            ax.text(left + 6, y, f"{left:.0f}", fontsize=7.5, va="center", bbox=dict(fc="white", ec="none", pad=0.8), zorder=3); yt.append((y, s)); y -= 1
        pos.append((y + 2, w)); y -= 0.55
    ax.set_yticks([a for a, _ in yt], [b for _, b in yt]); [ax.text(-0.075, p, f"Week {w}", transform=ax.get_yaxis_transform(), fontsize=8, weight="normal", ha="right", va="center") for p, w in pos]
    ax.set_ylim(y + 0.8, 0.7); ax.set_xlim(0, XM); ax.set_xlabel("Contribution to the WQI (points)", fontsize=8); ax.tick_params(axis="y", length=0)
    for v in (100, 200, 300): ax.axvline(v, color=STONE, lw=0.8, ls=(0, (2, 2)), zorder=1)
    for a, t in [(50, "Good or\nExcellent"), (150, "Poor"), (250, "Very poor"), ((300 + XM) / 2, "Unsuitable")]: ax.text(a, 1.0, t, transform=ax.get_xaxis_transform(), fontsize=7.5, ha="center", va="bottom", color=INK)
    ax.legend(handles=[plt.Rectangle((0, 0), 1, 1, fc=c, label=l) for _, l, c, _ in C], fontsize=7.5, frameon=True, facecolor="white", edgecolor="none", loc="lower right", bbox_to_anchor=(1.0, 0.02)); return fig


def uncertainty(A):
    sw = pd.read_csv(f"{A}/robust_station_week.csv"); st = pd.read_csv(f"{A}/robust_station.csv"); jk = pd.read_csv(f"{A}/robust_leave_week.csv")
    base_rc(); fig, (a, b) = plt.subplots(1, 2, figsize=(5.8, 3.7), width_ratios=[1.5, 1]); fig.subplots_adjust(left=0.09, right=0.985, top=0.92, bottom=0.2, wspace=0.36)
    for ax in (a, b):
        style(ax, None)
        for lo, hi, k in [(100, 200, "Poor"), (200, 300, "Very poor"), (300, 720, "Unsuitable")]: ax.axhspan(lo, hi, color=CLASS[k], alpha=0.26, lw=0, zorder=0)
    top = 1.04 * max(sw.mc_hi.max(), sw.boot_hi.max()); a.set_ylim(60, top); a.set_xlim(0.5, NW + 0.6)
    for _, r in sw.iterrows():
        c, m = STATION[r.station]; x = r.week + OFF[r.station]; a.plot([x, x], [r.mc_lo, r.mc_hi], color=c, lw=1.1, zorder=3); a.plot([x, x], [r.boot_lo, r.boot_hi], color=c, lw=4, alpha=0.55, zorder=3, solid_capstyle="butt"); a.plot(x, r.WQI, m, ms=5.5, mfc=c, mec="white", mew=0.8, zorder=4)
    for y, k in [(150, "Poor"), (250, "Very poor"), (700, "Unsuitable")]: a.text(0.55 if k != "Poor" else 1.6, y if k != "Unsuitable" else top - 22, k, fontsize=7.5, va="center")
    a.set_xticks(WK, XT, fontsize=7); a.set_ylabel("Water Quality Index", fontsize=8); letter(a, "a", -0.11, 1.02, "")
    S = {(r.source, r.station): r for _, r in st.iterrows()}; lo_, hi_ = min(st.lo.min(), jk.filter(like="WQI_").min().min()), max(st.hi.max(), jk.filter(like="WQI_").max().max()); b.set_ylim(lo_ - 14, hi_ + 14); b.set_xlim(-0.55, 2.55)
    for i, s in enumerate(SS):
        c, m = STATION[s]; r, z = S[("monte_carlo", s)], S[("bootstrap", s)]; b.plot([i, i], [r.lo, r.hi], color=c, lw=1.1, zorder=3); b.plot([i, i], [z.lo, z.hi], color=c, lw=4, alpha=0.55, zorder=3, solid_capstyle="butt"); b.plot(i, r.mean_WQI, m, ms=6, mfc=c, mec="white", mew=0.8, zorder=4)
        last, side = -1e9, 0     # digits closer than their own height stand side by side
        for v, w in sorted(zip(jk[f"WQI_{s}"], jk.left_out_week)):
            side = 1 - side if v - last < 0.035 * (hi_ - lo_ + 28) else 0; last = v; b.text(i + 0.27 + 0.15 * side, v, str(w), fontsize=7.5, ha="center", va="center", zorder=4)
    b.set_ylabel(f"{NAME}-week mean WQI", fontsize=8); b.set_xticks(range(3), SS); letter(b, "b", -0.17, 1.02, "")
    h = [plt.Line2D([], [], color=STATION[s][0], marker=STATION[s][1], ls="", ms=5.5, label=s) for s in SS] + [plt.Line2D([], [], color=STONE, lw=4, alpha=0.6, label="Interval, readings"), plt.Line2D([], [], color=STONE, lw=1.2, label="Interval, meter and weights"), plt.Line2D([], [], color=INK, marker="$1$", ls="", ms=4.5, label="mean without that week")]
    fig.legend(handles=h, loc="lower center", ncol=6, fontsize=7, frameon=False, columnspacing=0.8, handletextpad=0.35, handlelength=1.3, bbox_to_anchor=(0.5, 0)); return fig


def confusion(A):
    ex = json.load(open(os.path.join(DATA, "ml_nested_extra.json"))); res = pd.read_csv(os.path.join(DATA, "ml_nested_results.csv")); from matplotlib.colors import LinearSegmentedColormap
    cm = LinearSegmentedColormap.from_list("n", ["#FFFFFF", "#C6DBEF", "#2166AC"]); K = ["Poor", "Very\npoor", "Unsuit-\nable"]
    base_rc(); fig = plt.figure(figsize=(5.8, 4.9)); g = fig.add_gridspec(2, 2, height_ratios=[1, 0.95], left=0.265, right=0.985, top=0.94, bottom=0.095, hspace=0.62, wspace=0.42)
    for j, (k, t, L) in enumerate([("Decision Tree|A", "All five parameters", "a"), ("Decision Tree|B", "Without turbidity", "b")]):
        ax = fig.add_subplot(g[0, j]); M = np.array(ex["cm"][k]); ax.imshow(M / M.sum(1, keepdims=True), cmap=cm, vmin=0, vmax=1, aspect="auto"); letter(ax, L, -0.03, 1.04, t)
        for r in range(3):
            for c in range(3): ax.text(c, r, M[r, c], ha="center", va="center", fontsize=10, color="white" if M[r, c] / M[r].sum() > 0.6 else INK, weight="normal")
        ax.set_xticks(range(3), K, fontsize=7.5); ax.set_yticks(range(3), K if j == 0 else [""] * 3, fontsize=7.5); ax.tick_params(length=0); ax.set_xlabel("Predicted class", fontsize=8); ax.set_xticks(np.arange(-.5, 3), minor=True); ax.set_yticks(np.arange(-.5, 3), minor=True); ax.grid(which="minor", color="black", lw=0.5); ax.tick_params(which="minor", length=0)
        if j == 0: ax.set_ylabel("Actual class", fontsize=8)
        for s in ax.spines.values(): s.set_linewidth(0.6)
    ax = fig.add_subplot(g[1, :]); style(ax, "x"); N = {"Majority class": "Majority class", "Turbidity only": "Tree on turbidity only", "WQI limits": "WQI-formula limits"}; ch = ex["chance"]
    th = pd.read_csv(f"{A}/ml_threshold.csv").iloc[0]; rows = [r for _, r in res.iterrows()]; rows.insert(2, th); lab = [N.get(r.model, f"{r.model}, {'all five' if r.set == 'A' else 'no turbidity'}") for r in rows]
    for i, r in enumerate(rows):
        c = STONE if i < 3 else (NAVY if r.set == "A" else CLAY); ax.plot([r.boot_lo, r.boot_hi], [-i, -i], color=c, lw=2, zorder=3); ax.plot(r.acc, -i, "o" if r.model != "Random Forest" else "s", ms=6.5, color=c, mec="white", mew=0.8, zorder=4); ax.text(1.03, -i, f"{int(r.correct)}/{len(d)}", fontsize=7.5, va="center")
    ax.axvline(ch, color=CLASS["Unsuitable"], lw=1.1, ls=(0, (5, 2)), zorder=1); ax.text(ch + 0.012, -0.55, "chance level", fontsize=7.5, color="#8A2C22", va="center", bbox=dict(fc="white", ec="none", pad=0.6))
    ax.set_yticks([-i for i in range(len(rows))], lab, fontsize=7.5); ax.set_xlim(-0.02, 1.12); ax.set_ylim(-6.6, 0.6); ax.set_xticks([0, .2, .4, .6, .8, 1]); ax.set_xlabel("Accuracy (leave-one-day-out)", fontsize=8); letter(ax, "c", -0.012, 1.03, ""); return fig


def checks(A):
    p = pd.read_csv(f"{A}/ml_permutation.csv"); lc = pd.read_csv(f"{A}/ml_learning_curve.csv"); base_rc(); fig, (a, b) = plt.subplots(1, 2, figsize=(5.8, 2.9)); fig.subplots_adjust(left=0.2, right=0.985, top=0.9, bottom=0.27, wspace=0.32)
    style(a, "x"); letter(a, "a", -0.03, 1.03, "")
    for i, r in p.iterrows():
        a.plot([0, r.null_95], [-i, -i], color=PARCH2, lw=9, solid_capstyle="butt", zorder=2); a.plot([r.null_mean] * 2, [-i - .2, -i + .2], color=STONE, lw=1.4, zorder=3); a.plot(r.accuracy, -i, "o" if r.model != "Random Forest" else "s", ms=7, color=NAVY if r.set == "A" else CLAY, mec="white", zorder=4); a.text(1.08, -i, f"p = {r.p:.3f}" if r.p < .1 else f"p = {r.p:.2f}", fontsize=7.5, va="center", ha="left")
    a.set_yticks([-i for i in p.index], [f"{r.model},\n{'all five' if r.set == 'A' else 'no turbidity'}" for _, r in p.iterrows()], fontsize=7.5); a.set_xlim(0, 1.44); a.set_xticks([0, .5, 1]); a.set_ylim(-3.6, .6); a.set_xlabel("Accuracy", fontsize=8)
    style(b); letter(b, "b", -0.1, 1.03, "")
    for (fs, m), g in lc.groupby(["set", "model"]):
        g = g.dropna(); b.plot(g.train_days, g.acc_mean, color=NAVY if fs == "A" else CLAY, marker="o" if m == "Decision Tree" else "s", ls="-" if m == "Decision Tree" else (0, (3, 1.5)), lw=1.5, ms=5.5, mec="white", mew=0.7)
    k = int(lc.train_days.max()); b.set_ylim(0, 1.04); b.set_xticks(range(1, k + 1)); b.set_xlim(0.7, k + 0.3); b.set_ylabel("Accuracy", fontsize=8); b.set_xlabel("Training days", fontsize=8)
    fig.legend(handles=[plt.Line2D([], [], color=NAVY, lw=3, label="all five parameters"), plt.Line2D([], [], color=CLAY, lw=3, label="no turbidity"), plt.Line2D([], [], color=INK, marker="o", ls="-", ms=5, label="Decision Tree"), plt.Line2D([], [], color=INK, marker="s", ls=(0, (3, 1.5)), ms=5, label="Random Forest"), plt.Rectangle((0, 0), 1, 1, fc=PARCH2, label="95% of permutations")], loc="lower center", ncol=5, fontsize=7, frameon=False, columnspacing=1, handletextpad=0.4, handlelength=1.6); return fig


if __name__ == "__main__":
    A, out = (sys.argv + ["."])[1], (sys.argv + [".", "figures"])[2]
    for n, f in [("fig06_climate", climate), ("fig13_readings", readings), ("fig14_rain_turbidity", rain), ("fig15_wqi_contributions", contributions), ("fig16_wqi_uncertainty", lambda: uncertainty(A)), ("fig19_ml_confusion", lambda: confusion(A)), ("fig20_ml_checks", lambda: checks(A))]:
        fig = f(); fig.savefig(f"{out}/{n}.png", dpi=300); plt.close(fig); print(n)

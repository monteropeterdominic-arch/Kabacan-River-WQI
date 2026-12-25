"""Method schematics of the thesis (Figures 1, 3, 7 to 12), drawn from the study's own layers and settings.

Usage: python analysis/schematics.py <Kabacan_River_Twin/data folder> <folder with the catchment rasters> figures
One unit is 0.1 inch: 58 units are the 5.8 inch text width, and font sizes are true point sizes.
"""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import matplotlib.pyplot as plt, numpy as np, pandas as pd
from matplotlib.patches import FancyArrowPatch, Rectangle
from figstyle import *

HERE = os.path.dirname(os.path.abspath(__file__)); GREY, BLUE, ORANGE, LW = "#EDEDED", "#DCE6F1", "#F8D9C0", 0.6
DATA = os.path.join(HERE, "..", "data"); FIELD = pd.read_csv(os.path.join(DATA, "field_readings.csv"), parse_dates=["date"]).sort_values(["date", "time", "reading"])


def when(a, b): return f"{a.day} {a:%b}" if a == b else f"{a.day}–{b.day} {b:%b}" if a.month == b.month else f"{a.day} {a:%b}–{b.day} {b:%b}"


class Sheet:
    def __init__(s, h, w=58):
        base_rc(); s.w, s.h = w, h; s.fig = plt.figure(figsize=(w / 10, h / 10)); s.ax = s.fig.add_axes([0, 0, 1, 1]); s.ax.set_xlim(0, w); s.ax.set_ylim(0, h); s.ax.axis("off"); s.fit = []
    def box(s, x, y, w, h, t="", fc="white", size=7.5, bold=False, ls="-", ec="black", al="center", lw=LW, sp=1.3):
        s.ax.add_patch(Rectangle((x, y), w, h, fc=fc, ec=ec, lw=lw, ls=ls, zorder=1 if ls != "-" else 2))
        if t: s.fit.append((s.ax.text(x + (w / 2 if al == "center" else .8), y + h / 2, t, fontsize=size, weight="bold" if bold else "normal", ha=al, va="center", linespacing=sp, zorder=5), (x, y, w, h)))
    def group(s, x, y, w, h): s.box(x, y, w, h, ls=(0, (4, 2.5)), ec="#555555", fc="none")
    def text(s, x, y, t, size=7.5, ha="center", va="center", **k): return s.ax.text(x, y, t, fontsize=size, ha=ha, va=va, zorder=6, **k)
    def arrow(s, *p, both=False):
        """Right-angled path through the points, thin line and a small head."""
        P = np.array(p, float); s.ax.plot(P[:-1, 0], P[:-1, 1], color="black", lw=.7, zorder=3, solid_capstyle="butt") if len(P) > 2 else None
        s.ax.add_patch(FancyArrowPatch(P[-2], P[-1], arrowstyle="-|>", mutation_scale=6.5, lw=.7, color="black", shrinkA=0, shrinkB=0, zorder=4, joinstyle="miter"))
    def line(s, xs, ys, lw=LW, **k): s.ax.plot(xs, ys, color=k.pop("color", "black"), lw=lw, zorder=k.pop("zorder", 3), solid_capstyle="butt", **k)
    def sub(s, x, y, w, h): a = s.fig.add_axes([x / s.w, y / s.h, w / s.w, h / s.h]); [q.set_linewidth(LW) for q in a.spines.values()]; return a
    def letter(s, x, y, t): s.text(x, y, t, 9, "left", weight="bold")
    def check(s):
        s.fig.canvas.draw(); r = s.fig.canvas.get_renderer(); inv = s.ax.transData.inverted(); o = []
        for t, (x, y, w, h) in s.fit:
            b = t.get_window_extent(r).transformed(inv); d = max(x + .3 - b.x0, b.x1 - x - w + .3, y + .1 - b.y0, b.y1 - y - h + .1)
            if d > 0: o.append((t.get_text()[:30], round(d, 1)))
        return o


def reach(a, L, scale=True, label=True, ms=6.5):
    """True plan view of the sampled reach, from the OpenStreetMap channel line."""
    from shapely.ops import substring
    q = np.array(substring(L.line, L.at["S1"] - 700, L.at["S3"] + 500).coords); a.plot(q[:, 0], q[:, 1], color=RIVER, lw=1.8, zorder=2)
    for s, p in L.pt.items():
        c, m = STATION[s]; a.plot(p.x, p.y, m, ms=ms, mfc=c, mec="black", mew=.5, zorder=4)
        if label: a.annotate(s, (p.x, p.y), {"S1": (0, 7), "S2": (-8, -7), "S3": (8, 5)}[s], textcoords="offset points", fontsize=7.5, weight="bold", ha="center", va="center")
    a.set_aspect("equal", "datalim"); a.set_xticks([]); a.set_yticks([])


def f01(L, G):
    s = Sheet(60)
    for y, h, t in [(44.5, 15, "Input"), (18.5, 24, "Process"), (0.5, 16, "Output")]: s.box(0.3, y, 8.4, h, t, BLUE, 8, True); s.group(10.6, y, 47, h); s.line([8.7, 10.6], [y + h / 2] * 2)
    s.arrow((4.5, 44.5), (4.5, 42.5)); s.arrow((4.5, 18.5), (4.5, 16.5))
    a = s.sub(11.6, 45.5, 19.4, 13); reach(a, L); a.margins(.08, .2)
    s.box(33, 53.4, 23.6, 5.1, "Field readings at S1, S2, and S3\npH, turbidity, TDS, DO, EC"); s.box(33, 49.4, 23.6, 3.2, "Rainfall, weather, water temperature"); s.box(33, 45.5, 23.6, 3.1, "Elevation, land cover, soil")
    s.box(12, 38.2, 44.2, 3.3, "Data verification and organization by station and sampling week", GREY); s.arrow((34, 44.5), (34, 41.5))
    C = [("Water quality index", ["Quality rating, $Q_i$", "Unit weight, $W_i$", "WQI and class", "Ranking of stations"]), ("Statistical analysis", ["Descriptive statistics", "Spearman correlation", "ANOVA, Kruskal–Wallis", "Station-visit tests"]), ("Classification and sensitivity", ["Decision Tree", "Random Forest", "Parameter importance", "Scenarios and tiers"])]
    for k, (t, items) in enumerate(C):
        x = 12 + k * 15; s.box(x, 32.6, 14.2, 3.2, t, GREY, 7.5 if k < 2 else 7, True); s.arrow((x + 7.1, 38.2), (x + 7.1, 35.8)); s.box(x, 19.6, 14.2, 13, "\n".join(items), sp=1.75)
    for k, t in enumerate(["WQI class of each\nstation and week", "Differences among\nstations", "Parameters that\ncontrol the class"]): x = 12 + k * 15; s.box(x, 9.8, 14.2, 5.2, t); s.arrow((x + 7.1, 19.6), (x + 7.1, 15)); s.arrow((x + 7.1, 9.8), (x + 7.1, 6.8))
    s.box(12, 1.8, 44.2, 5, "Suitability of the Kabacan River as a raw-water source\nand the treatment required", ORANGE, 8, True); return s


def f03(L, G):
    import geopandas as gpd, rasterio, maps
    from rasterio.warp import reproject, Resampling
    from shapely.geometry import box
    s = Sheet(44); s.text(14, 43, "Input data", 8, weight="bold"); s.text(37.4, 43, "Processing", 8, weight="bold"); s.text(51.5, 43, "Products", 8, weight="bold")
    s.group(0.3, 0.5, 27.4, 41.4); s.group(30.2, 0.5, 13.6, 41.4); s.group(46.3, 0.5, 11.4, 41.4)
    C = gpd.read_file(f"{G}/catchment_S1.gpkg").to_crs(32651); C = C[(C.area / 1e6).between(600, 750)]; b = C.total_bounds; w_, h_ = b[2] - b[0] + 3000, 0; h_ = w_ * 9.6 / 12.6; cy = (b[1] + b[3]) / 2; e = (b[0] - 1500, cy - h_ / 2, b[0] - 1500 + w_, cy + h_ / 2)
    L2 = maps.Layers.__new__(maps.Layers); L2.T = G; mask = gpd.GeoSeries([box(*e).difference(C.union_all())]); rv = gpd.read_file(f"{G}/rivers_catchment.gpkg").to_crs(32651); W, H = int(w_ / 90), int(h_ / 90)
    lc = np.zeros((H, W), "uint8")
    with rasterio.open(f"{G}/worldcover_2021.tif") as r: reproject(rasterio.band(r, 1), lc, dst_transform=rasterio.transform.from_bounds(*e, W, H), dst_crs="EPSG:32651", resampling=Resampling.mode)
    B = np.ones((H, W, 3)); [B.__setitem__(lc == k, plt.matplotlib.colors.to_rgb(c)) for k, c in {10: "#5E8C61", 30: "#D9CF7A", 40: "#E0A458", 50: "#A8382C", 80: RIVER}.items()]
    cl = sum(L2.raster(f"soil_clay_{d}.tif", e, 150)[0] * t for d, t in [("0-5cm", 5), ("5-15cm", 10), ("15-30cm", 15)]) / 300; cl = np.where(cl < 5, np.nan, cl)
    mon = json.load(open(os.path.join(HERE, "..", "data", "nasa_power_kabacan.json")))["monthly"]
    T = ["Elevation (AW3D30, 30 m)", "Rivers (OpenStreetMap)", "Land cover (WorldCover, 10 m)", "Soil texture (SoilGrids 2.0)", "Rainfall (NASA POWER)", "Imagery and field positions"]
    for k, t in enumerate(T):
        x, y = 1 + (k % 2) * 13.3, 29.6 - (k // 2) * 13.6; s.text(x + 6.3, y + 10.9, t, 6.6 if k == 2 else 7); a = s.sub(x, y, 12.6, 9.6); a.set_xticks([]); a.set_yticks([])
        if k == 4: a.bar(range(12), [mon[str(i)][0] for i in range(1, 13)], color="#9ECAE1", ec="black", lw=.4, width=.75); a.set_xticks(range(12), list("JFMAMJJASOND"), fontsize=5.5); a.tick_params(length=0, pad=-6.5); a.set_ylim(-45, 290); a.axhline(0, color="black", lw=.4); continue
        if k == 5: ex = maps.around(L, 5200, 5200 * 9.6 / 12.6); a.imshow(maps.photo(L, ex, res=14), extent=(ex[0], ex[2], ex[1], ex[3])); reach(a, L, label=False, ms=5); a.set_xlim(ex[0], ex[2]); a.set_ylim(ex[1], ex[3]); continue
        if k == 0: a.imshow(maps.relief(L2, e, 90, "dem_utm.tif")[0], extent=(e[0], e[2], e[1], e[3]))
        if k == 2: a.imshow(B, extent=(e[0], e[2], e[1], e[3]))
        if k == 3: a.imshow(cl, extent=(e[0], e[2], e[1], e[3]), cmap="YlOrBr", vmin=22, vmax=50)
        if k == 1: rv.plot(ax=a, color=RIVER, lw=.5)
        mask.plot(ax=a, color="white", lw=0, zorder=2); C.boundary.plot(ax=a, color="black", lw=.7, zorder=3); a.set_xlim(e[0], e[2]); a.set_ylim(e[1], e[3]); a.set_xlabel(""); a.set_ylabel("")
    P = ["Catchment delineation\nand stream order\n(GRASS GIS, SuperMap)", "Zonal statistics of\nelevation, slope,\nland cover, and soil", "Buffers: 500 m around\nstations, 100 m along\nthe banks", "Distance along the\nchannel, S1 to S3"]; Q = ["Study area map\n(Figure 2)", "Catchment profile\n(Figures 4 and 18)", "Riparian land use\n(Figure 5)", "Rainfall climate\n(Figure 6)"]
    for k in range(4): y = 32.4 - k * 10.2; s.box(31, y, 12, 8, P[k], size=7); s.box(47, y, 10, 8, Q[k], ORANGE, 7)
    s.arrow((27.7, 21.2), (30.2, 21.2)); s.arrow((43.8, 21.2), (46.3, 21.2)); return s


def f07(L, G):
    s = Sheet(56); s.letter(0, 55, "a"); a = s.sub(3, 37, 54.5, 18); reach(a, L, label=False, ms=8); a.margins(.03, .12)
    T = {"S1": ("S1, upstream reference\nkm 0.00", (-2, 24), "center"), "S2": ("S2, proposed intake\nkm 4.28", (-11, 1), "right"), "S3": ("S3, downstream\nkm 7.99", (12, 10), "left")}
    for k, p in L.pt.items(): t, o, h = T[k]; a.annotate(t, (p.x, p.y), o, textcoords="offset points", fontsize=7.5, ha=h, va="center", linespacing=1.25)
    x0, x1 = a.get_xlim(); y0, y1 = a.get_ylim(); w, h = x1 - x0, y1 - y0; X, Y = x0 + w * .03, y0 + h * .07; a.add_patch(Rectangle((X, Y), 500, h * .018, fc="black", ec="black", lw=.5)); a.add_patch(Rectangle((X + 500, Y), 500, h * .018, fc="white", ec="black", lw=.5)); [a.text(X + v, Y + h * .035, t, fontsize=7, ha="center", va="bottom") for v, t in [(0, "0"), (500, "0.5"), (1000, "1 km")]]
    a.annotate("", (x0 + w * .60, y0 + h * .47), (x0 + w * .70, y0 + h * .435), arrowprops=dict(arrowstyle="-|>", lw=.8, color="black")); a.text(x0 + w * .65, y0 + h * .54, "Flow", fontsize=7.5, ha="center", va="center"); a.annotate("N", (x0 + w * .965, y1 - h * .06), (x0 + w * .965, y1 - h * .30), fontsize=8, weight="bold", ha="center", va="center", arrowprops=dict(arrowstyle="-|>", lw=.9, color="black"))
    s.letter(0, 34.6, "b"); xs = [23, 38, 51]; top = 34.9; s.line([3, 57.5], [top] * 2, .9); s.line([3, 57.5], [30.4] * 2, .5); s.line([3, 57.5], [13.9] * 2, .9)
    s.text(3.6, 32.7, "Week", 7.5, "left"); s.text(10.6, 32.7, "Date", 7.5, "left"); [s.text(x, 32.7, t, 7.5) for x, t in zip(xs, ["Day 1\n(morning, afternoon)", "Day 2\n(morning, afternoon)", "Day 3\n(morning)"])]
    rows = []
    for w, g in FIELD[FIELD.station == "S1"].groupby("week"):
        q = ["".join("l" if t == "lab" else "f" for t in sorted(x.turb_source)) for _, x in g.groupby("date")]; rows.append([str(w), when(g.date.min(), g.date.max())] + q + [""] * (3 - len(q)))
    n = len(rows); rows += [[f"{n + 1}–8" if n < 7 else "8", "Scheduled", "oo", "oo", "o"]] if n < 8 else []; dy = 16.2 / len(rows)
    for j, (wk, dt, *d) in enumerate(rows):
        y = 30.2 - (j + .5) * dy; s.text(3.6, y, wk, 7.5, "left"); s.text(10.6, y, dt, 7.5, "left")
        for x, q in zip(xs, d):
            for i, c in enumerate(q): s.ax.plot(x + (i - (len(q) - 1) / 2) * 1.9, y, "o" if c != "l" else "D", ms=6 if c != "l" else 5.4, mfc={"f": "black", "l": "#E69F00", "o": "white"}[c], mec="black", mew=.6, zorder=5)
    for x, m, c, t in [(8, "o", "black", "Taken"), (17, "D", "#E69F00", "Taken, turbidity by laboratory"), (39, "o", "white", "Not yet taken")]: s.ax.plot(x, 12.2, m, ms=5.5, mfc=c, mec="black", mew=.6); s.text(x + 1.2, 12.2, t, 7, "left")
    s.letter(0, 9.6, "c"); s.line([3, 57.5], [9.9] * 2, .9); s.line([3, 57.5], [6.9] * 2, .5); s.line([3, 57.5], [.7] * 2, .9); cx = [18, 26.5, 35, 43.5, 52.5]
    for x, t, u in zip(cx, ["pH", "Turbidity", "TDS", "DO", "EC"], ["6.5–8.5", "≤ 5 NTU", "≤ 600 mg/L", "≥ 5 mg/L", "≤ 900 µS/cm"]): s.text(x, 8.4, t); s.text(x, 5.2, u); s.text(x, 2.4, "In situ" if t != "Turbidity" else "Field, lab check")
    s.text(3.6, 8.4, "Parameter", 7.5, "left"); s.text(3.6, 5.2, "Limit", 7.5, "left"); s.text(3.6, 2.4, "Measurement", 7.5, "left"); return s


def f08(L, G):
    s = Sheet(27); S = [("Calibration", "All meters, every\nsampling day"), ("Station record", "S1, S2, then S3: date, time,\nweather, coordinates"), ("In situ reading", "pH, TDS, DO, EC, turbidity,\nwater temperature"), ("Laboratory check", "One split sample per\nstation, cooled"), ("Field observation", "Rain gauge, river stage,\nnearby activity"), ("Encoding", "One row per reading,\nsame day")]
    P = [(.3, 17), (20.3, 17), (40.3, 17), (40.3, 6.5), (20.3, 6.5), (.3, 6.5)]
    for k, ((t, b), (x, y)) in enumerate(zip(S, P)): s.box(x, y + 5.9, 17.4, 3, f"{k + 1}. {t}", BLUE, 7.5, True); s.box(x, y, 17.4, 5.9, b)
    [s.arrow(a, b) for a, b in [((17.7, 21.4), (20.3, 21.4)), ((37.7, 21.4), (40.3, 21.4)), ((49, 17), (49, 15.4)), ((40.3, 10.9), (37.7, 10.9)), ((20.3, 10.9), (17.7, 10.9)), ((9, 6.5), (9, 4.3))]]
    s.box(.3, .5, 57.4, 3.8, "Dataset: each reading linked to its station, date, time, and antecedent rainfall", ORANGE); return s


def f09(L, G):
    s = Sheet(66); s.box(12, 61.6, 34, 3.8, "Field and rainfall records", GREY, 8, True); s.box(12, 56, 34, 3.8, "Screening for errors, gaps, and outliers"); s.arrow((29, 61.6), (29, 59.8)); s.box(5, 50.6, 22, 3.6, "Reading level (each reading)"); s.box(31, 50.6, 22, 3.6, "Station-week level (weekly mean)"); s.arrow((22, 56), (22, 54.2)); s.arrow((36, 56), (36, 54.2))
    O = [("Objective 1\nCharacteristics", ["Mean, SD,\nminimum, maximum", "Spearman\ncorrelation", "Comparison with\nstandards"]), ("Objective 2\nWQI and ranking", ["Weighted\narithmetic WQI", "Class and\nstation rank", "Bootstrap and\nMonte Carlo intervals"]), ("Objective 3\nSpatial variation", ["Two-way ANOVA,\nTukey HSD", "Kruskal–Wallis", "Mixed model and\nstation-visit means"]), ("Objective 4\nClassification", ["Decision Tree,\nRandom Forest", "Nested leave-one-\nday-out validation", "Baselines and\nlabel permutation"]), ("Objective 5\nSensitivity", ["Three parameter\nscenarios", "Three-tier change\n(low, base, high)", "Recalculated WQI\nand class"])]
    s.line([29, 29], [50.0, 49.2]); s.line([16, 16, 42, 42], [50.6, 50, 50, 50.6], .7)
    for k, (t, m) in enumerate(O):
        y = 41.3 - k * 8.6; s.box(.3, y, 12.6, 6.6, t, BLUE, 7.5, True); s.group(14.8, y - .5, 42.9, 7.6); s.line([12.9, 14.8], [y + 3.3] * 2)
        for j, q in enumerate(m): x = 16 + j * 14.1; s.box(x, y + .4, 12.6, 5.8, q); j < 2 and s.arrow((x + 12.6, y + 3.3), (x + 14.1, y + 3.3))
        s.arrow((36.2, 49.3 if k == 0 else y + 8.1), (36.2, y + 7.1))
    s.line([29, 36.2], [49.3, 49.3], .7); s.arrow((36.2, 6.4), (36.2, 4.6)); s.box(14.8, .5, 42.9, 4.1, "Suitability of the river, most suitable reach, and treatment required", ORANGE, 7.5, True); return s


def f10(L, G, station="S2", week=3):
    import wqi_analysis as W
    v = FIELD[(FIELD.station == station) & (FIELD.week == week)][W.PARAMS].mean(); q = {p: W.qi(p, v[p]) for p in W.PARAMS}; c = {p: W.W[p] * q[p] for p in W.PARAMS}; tot = sum(c.values())
    s = Sheet(38); s.letter(0, 37, "a"); cx = [4, 17.5, 29, 40, 49, 56.8]; H = ["Parameter", "Measured", "Standard, $S_i$ (ideal)", "$Q_i$", "$W_i$", "$W_iQ_i$"]
    R = [(t, f"{v[p]:.{k}f}", f"{W.S[p]:g} ({W.V_IDEAL[p]:g})", f"{q[p]:.1f}", f"{W.W[p]:.4f}", f"{c[p]:.{m}f}") for p, t, k, m in [("turbidity", "Turbidity (NTU)", 2, 1), ("DO", "DO (mg/L)", 2, 1), ("pH", "pH", 2, 1), ("TDS", "TDS (mg/L)", 1, 2), ("EC", "EC (µS/cm)", 1, 2)]]
    s.line([3, 57.5], [37.3] * 2, .9); s.line([3, 57.5], [34.1] * 2, .5)
    for j, (x, t) in enumerate(zip(cx, H)): ha = "left" if j == 0 else ("right" if j == 5 else "center"); s.text(x, 35.7, t, 7.5, ha); [s.text(x, 32.4 - i * 2.8, r[j], 7.5, ha) for i, r in enumerate(R)]
    s.line([3, 57.5], [19.6] * 2, .5); s.text(4, 18, r"WQI $= \Sigma W_iQ_i \, / \, \Sigma W_i$", 7.5, "left"); s.text(49, 18, "1.0000", 7.5); s.text(56.8, 18, f"{tot:.1f}", 7.5, "right", weight="bold"); s.line([3, 57.5], [16.4] * 2, .9)
    top = max(100 * np.ceil(tot * 1.06 / 100), 400); s.letter(0, 13.6, "b"); a = s.sub(3.4, 4.2, 53, 6.2); left = 0
    for x, k, t in [(c["turbidity"], "#B07D4F", "Turbidity"), (c["DO"], "#4C78A8", "DO"), (c["pH"] + c["TDS"] + c["EC"], "#BFBFBF", "pH, TDS, EC")]: a.barh(0, x, left=left, color=k, ec="black", lw=.5, height=.5, label=t); left += x
    [a.axvline(x, color="black", lw=.6, ls=(0, (3, 2))) for x in (50, 100, 200, 300)]; a.set_xlim(0, top); a.set_ylim(-.5, .5); a.set_yticks([]); a.set_xticks([0, 50] + list(range(100, int(top) + 1, 100))); a.tick_params(width=.6, length=2.5, direction="in", labelsize=7.5); a.set_xlabel(f"WQI, {station} in week {week}", fontsize=8, labelpad=2)
    for x, t in [(25, "Excel-\nlent"), (75, "Good"), (150, "Poor"), (250, "Very poor"), ((300 + top) / 2, "Unsuitable")]: a.text(x, .56, t, fontsize=7 if x > 30 else 6.5, ha="center", va="bottom", linespacing=1)
    a.legend(fontsize=7, frameon=False, ncol=3, loc="lower right", bbox_to_anchor=(1.0, 1.28), borderaxespad=0, handlelength=1.2, columnspacing=1.2); return s


def f11(L, G):
    """Every sampling day is one column, so the diagram grows by itself."""
    D = FIELD.groupby("date").size(); k = len(D); n = int(D.sum()); TR, TE, VA = "#D6E4F0", "#E8955C", "#FFE08A"; big = k <= 12
    h = min(2.0, 20 / k); w = 23.6 / k; s = Sheet(19 + h * k); top = s.h - 6.0
    def loop(x0, m, letter, title, label, diag):
        s.letter(x0 - 4.6, s.h - 1.0, letter); s.text(x0 - 2.8, s.h - 1.0, title, 7.5, "left")
        for i in range(m):
            for j in range(k): held = j >= m; s.box(x0 + j * w, top - (i + 1) * h, w, h, fc="white" if held else diag if i == j else TR, ls=(0, (2, 1.4)) if held else "-", lw=.5)
            if big or i in (0, m - 1): s.text(x0 - .6, top - (i + .5) * h, f"{i + 1}", 7, "right")
        s.text(x0 - 3.4, top - m * h / 2, label, 7.5, rotation=90)
        for j, (t, q) in enumerate(D.items()):
            if big or j % 3 == 0: s.text(x0 + (j + .5) * w, top + 1.9, str(t.day), 7); s.text(x0 + (j + .5) * w, top + .7, f"({q})", 6)
        s.text(x0 + k * w / 2, top + 3.4, f"Sampling day, {D.index[0]:%B}" + ("" if D.index[0].month == D.index[-1].month else f" to {D.index[-1]:%B}") + " (readings)", 7)
    loop(5.0, k, "a", "Outer loop, test", "Fold", TE); loop(34.2, k - 1, "b", f"Inner loop of fold {k}, tuning", "Fold", VA); y = top - k * h - 2.0
    for x, c, t, ls in [(5.0, TR, "Training days", "-"), (17.5, TE, "Test day", "-"), (27.2, VA, "Validation day", "-"), (40.5, "white", "Held-out test day", (0, (2, 1.4)))]: s.box(x, y - .7, 2.2, 1.4, fc=c, ls=ls, lw=.5); s.text(x + 2.9, y, t, 7, "left")
    s.letter(.4, 8.7, "c")
    for i, (t, b) in enumerate([("Test predictions", f"Pooled, n = {n}; 95% interval\nfrom resampled days"), ("Baselines", "Majority class; turbidity tree;\nWQI-formula limits"), ("Permutation test", "Labels shuffled, whole\nprocedure repeated")]): x = 3 + i * 18.6; s.box(x, 4.7, 17.3, 2.7, t, GREY, 7.5, True); s.box(x, .4, 17.3, 4.3, b, size=7)
    s.arrow((20.3, 3.9), (21.6, 3.9)); s.arrow((38.9, 3.9), (40.2, 3.9)); return s


def f12(L, G):
    s = Sheet(41); s.box(16, 37, 26, 3.6, "Baseline: mean of weekly values at each station", GREY); s.arrow((22, 37), (22, 35.8), (13.5, 35.8), (13.5, 34)); s.arrow((36, 37), (36, 35.8), (43.5, 35.8), (43.5, 34))
    s.letter(0, 34.4, "a"); s.box(3, 31, 21, 3, "Scenario analysis", BLUE, 7.5, True); s.group(3, 9.6, 21, 21.4)
    for k, (t, b) in enumerate([("Rainfall and runoff", "Turbidity +30%"), ("Agricultural and urban runoff", "TDS +25%, EC +15%"), ("Organic pollution", "DO −20%")]): s.box(4, 24.6 - k * 7, 19, 5.6, f"{t}\n{b}", sp=1.5)
    s.letter(27.2, 34.4, "b"); s.box(30, 31, 27.7, 3, "Tiered sensitivity analysis", BLUE, 7.5, True); a = s.sub(37.2, 12.9, 20.5, 16.9); N = ["pH", "Turbidity", "TDS", "DO", "EC"]
    for i, n in enumerate(N): a.plot([-1, 1], [-i, -i], color="black", lw=.7, zorder=1); [a.plot(v, -i, "o", ms=6, mfc=c, mec="black", mew=.6, zorder=3) for v, c in [(-1, "#D6E4F0"), (0, "white"), (1, ORANGE)]]; [a.text(v, -i + .24, t, fontsize=7, ha="center", va="bottom") for v, t in [(-1, "−0.5" if i == 0 else "−20%"), (1, "+0.5" if i == 0 else "+20%")]]
    a.set_yticks([-i for i in range(5)], N, fontsize=7.5); a.set_xticks([-1, 0, 1], ["Tier 1\n(low)", "Tier 2\n(baseline)", "Tier 3\n(high)"], fontsize=7.5); a.set_xlim(-1.45, 1.45); a.set_ylim(-4.5, .75); a.tick_params(width=.6, length=2.5, direction="in")
    s.arrow((13.5, 9.6), (13.5, 7.4)); s.arrow((43.5, 9.2), (43.5, 7.4)); s.box(3, 4.4, 54.7, 3, "Recalculation of $Q_i$, WQI, and class at each station"); s.arrow((30, 4.4), (30, 3.4)); s.box(3, .4, 54.7, 3, "Change in WQI and class relative to the baseline", ORANGE); return s


ALL = {"fig01_concept": f01, "fig03_gis_workflow": f03, "fig07_sampling_design": f07, "fig08_data_collection": f08, "fig09_analysis_pipeline": f09, "fig10_wqi_walkthrough": f10, "fig11_ml_validation": f11, "fig12_scenario_logic": f12}
if __name__ == "__main__":
    import maps
    L, G, out = maps.Layers(sys.argv[1]), sys.argv[2], sys.argv[3]
    for n, f in ALL.items(): s = f(L, G); print(n, s.check()); s.fig.savefig(f"{out}/{n}.png", dpi=300); plt.close(s.fig)

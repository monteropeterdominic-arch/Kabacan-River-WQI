"""Thesis maps (study area, riparian reaches, WQI by week, catchment) in the shared figure style.

Usage: python analysis/maps.py <Kabacan_River_Twin/data folder> figures
Layers: Copernicus Sentinel-2 image of 8 Dec 2026, OpenStreetMap river and roads, Copernicus 30 m DEM,
SuperMap stream orders, catchment polygon. All maps are drawn in UTM zone 51N (EPSG:32651).
"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import geopandas as gpd, matplotlib.pyplot as plt, numpy as np, pandas as pd, rasterio
from matplotlib.colors import LightSource, LinearSegmentedColormap
from matplotlib.patheffects import withStroke
from rasterio.warp import calculate_default_transform, reproject, Resampling
from shapely.geometry import Point, box
from shapely.ops import linemerge, substring, unary_union
from figstyle import *
from pyproj import Transformer
import json

NAVY = "black"

UTM = 32651; HERE = os.path.dirname(os.path.abspath(__file__))
ST = {"S1": (124.86730, 7.11445, 0.00), "S2": (124.84363, 7.11598, 4.28), "S3": (124.82904, 7.12718, 7.99)}
HALO = [withStroke(linewidth=2.2, foreground="white")]


class Layers:
    def __init__(self, T):
        self.T = T; self.riv = gpd.read_file(f"{T}/Kabacan_River.shp").to_crs(UTM); m = unary_union(self.riv.geometry); self.line = linemerge(m) if m.geom_type == "MultiLineString" else m
        self.pt = {k: gpd.GeoSeries([Point(v[0], v[1])], crs=4326).to_crs(UTM).iloc[0] for k, v in ST.items()}; self.at = {k: self.line.project(p) for k, p in self.pt.items()}
        self.roads = gpd.read_file(f"{T}/context/Roads_OSM.shp").to_crs(UTM)

    def raster(self, f, ext, res):
        """Warp a raster to UTM on the map window (left, bottom, right, top)."""
        with rasterio.open(f"{self.T}/{f}") as s:
            w, h = int((ext[2] - ext[0]) / res), int((ext[3] - ext[1]) / res); out = np.full((s.count, h, w), np.nan, "float32"); tr = rasterio.transform.from_bounds(*ext, w, h)
            for b in range(s.count): reproject(rasterio.band(s, b + 1), out[b], dst_transform=tr, dst_crs=f"EPSG:{UTM}", resampling=Resampling.bilinear, dst_nodata=np.nan)
        return out


def photo(L, ext, res=8, soft=0.12):
    a = L.raster("s2/TC_20261208.tif", ext, res); o = np.zeros(a.shape[1:] + (3,))
    for i in range(3): v = a[i][np.isfinite(a[i]) & (a[i] > 0)]; lo, hi = np.percentile(v, [2, 98]); o[..., i] = np.clip((np.nan_to_num(a[i]) - lo) / (hi - lo), 0, 1) ** 0.85
    g = o.mean(-1, keepdims=True); o = g + (o - g) * 0.75; return o * (1 - soft) + soft


def furniture(ax, ext, km, at=(0.03, 0.045), north=(0.965, 0.93)):
    W_, H_ = ext[2] - ext[0], ext[3] - ext[1]; x, y = ext[0] + at[0] * W_, ext[1] + at[1] * H_; h = H_ * 0.013
    ax.add_patch(plt.Rectangle((x, y), km * 500, h, fc=NAVY, ec=NAVY, lw=.6, zorder=9)); ax.add_patch(plt.Rectangle((x + km * 500, y), km * 500, h, fc="white", ec=NAVY, lw=.6, zorder=9))
    for v, t in [(0, "0"), (km * 500, f"{km/2:g}"), (km * 1000, f"{km:g} km")]: ax.text(x + v, y + h * 1.6, t, fontsize=7, ha="center", va="bottom", zorder=9, path_effects=HALO)
    if north:
        nx, ny = ext[0] + north[0] * W_, ext[1] + north[1] * H_; s = H_ * .05
        ax.add_patch(Polygon([(nx, ny + s), (nx - s * .42, ny - s * .5), (nx, ny - s * .2), (nx + s * .42, ny - s * .5)], fc=NAVY, ec="white", lw=.8, zorder=9)); ax.text(nx, ny - s * .75, "N", fontsize=8, weight="bold", ha="center", va="top", zorder=9, path_effects=HALO)
    ax.set_xlim(ext[0], ext[2]); ax.set_ylim(ext[1], ext[3]); ax.set_xticks([]); ax.set_yticks([]); ax.set_xlabel(""); ax.set_ylabel(""); [s.set_edgecolor(NAVY) or s.set_linewidth(.6) for s in ax.spines.values()]


def grat(ax, ext, step, x=True, y=True, nd=2):
    """Longitude and latitude ticks on the frame."""
    f = Transformer.from_crs(UTM, 4326, always_xy=True); g = Transformer.from_crs(4326, UTM, always_xy=True); (l0, b0), (l1, b1) = f.transform(ext[0], ext[1]), f.transform(ext[2], ext[3]); k = lambda a, b: np.arange(np.ceil(a / step), np.floor(b / step) + 1) * step
    X, Y = k(l0, l1), k(b0, b1); ax.set_xticks([g.transform(v, b0)[0] for v in X], [f"{v:.{nd}f}°E" for v in X] if x else [""] * len(X), fontsize=6.5); ax.set_yticks([g.transform(l0, v)[1] for v in Y], [f"{v:.{nd}f}°N" for v in Y] if y else [""] * len(Y), fontsize=6.5, rotation=90, va="center"); ax.tick_params(width=.6, length=2.5, pad=2)


def base(ax, L, ext, roads=True, **k):
    ax.imshow(photo(L, ext, **k), extent=(ext[0], ext[2], ext[1], ext[3]), interpolation="bilinear", zorder=0)
    if roads:
        for h, w in [("unclassified", .5), ("tertiary", .8), ("secondary", 1.1), ("primary", 1.4), ("trunk", 1.4)]: L.roads[L.roads.hw == h].clip(box(*ext)).plot(ax=ax, color="white", lw=w, alpha=.85, zorder=1)
    L.riv.plot(ax=ax, color="white", lw=4.2, zorder=2); L.riv.plot(ax=ax, color=RIVER, lw=2.4, zorder=3)


def around(L, w, h, cx=None, cy=None):
    xs, ys = [p.x for p in L.pt.values()], [p.y for p in L.pt.values()]; cx = cx or (min(xs) + max(xs)) / 2; cy = cy or (min(ys) + max(ys)) / 2; return (cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2)


def flow(ax, L, s, d=650, off=(0, 260)):
    a, b = L.line.interpolate(L.at[s]), L.line.interpolate(L.at[s] + d); v = np.array([b.x - a.x, b.y - a.y]); v /= np.hypot(*v); c = L.line.interpolate(L.at[s] + d / 2); p = np.array([c.x + off[0], c.y + off[1]])
    ax.add_patch(FancyArrowPatch(p - v * 260, p + v * 260, arrowstyle="-|>", mutation_scale=11, color=NAVY, lw=1.6, zorder=6)); ax.text(p[0], p[1] + 70, "flow", fontsize=7.5, ha="center", va="bottom", zorder=6, path_effects=HALO)


def relief(L, ext, res, f="raw/dem_hydro_wide.tif"):
    z = L.raster(f, ext, res)[0]; z = np.where(z < -50, 0, np.nan_to_num(z)); cm = LinearSegmentedColormap.from_list("h", ["#7FA66B", "#C9CF96", "#EADFC6", "#D2AE7E", "#A77B57", "#8B6E63", "#F5F2EC"]); return LightSource(315, 45).shade(z, cmap=cm, vert_exag=1.5, dx=res, dy=res, blend_mode="soft", vmin=0, vmax=2950), cm


def study_area(L):
    """(a) Philippines, (b) catchment, (c) study reach."""
    base_rc(); H = 5.75; fig = plt.figure(figsize=(5.8, H)); C = gpd.read_file(f"{L.T}/Catchment_S3.shp").to_crs(UTM); b = C.total_bounds
    a = fig.add_axes([.06, 3.62 / H, 1.32 / 5.8, 2.02 / H]); pts = C.to_crs(4326).total_bounds
    for r in json.load(open(os.path.join(HERE, "..", "data", "philippines_ne10m.json"))): a.fill(*zip(*r), fc="#E3E3E3", ec="black", lw=.3)
    a.add_patch(plt.Rectangle((pts[0] - .25, pts[1] - .25), pts[2] - pts[0] + .5, pts[3] - pts[1] + .5, fc="none", ec=CLAY, lw=1.2)); a.set_xlim(116.6, 127.2); a.set_ylim(4.3, 20.0); a.set_aspect(1 / np.cos(np.radians(12)), "datalim"); a.set_xticks([118, 122, 126], ["118°E", "122°E", "126°E"], fontsize=6.5); a.set_yticks([5, 10, 15, 20], ["5°N", "10°N", "15°N", "20°N"], fontsize=6.5, rotation=90, va="center"); a.tick_params(width=.6, length=2.5, pad=2); a.text(124.6, 17.6, "Philippines", fontsize=7, ha="center"); a.text(125.0, 5.0, "b", fontsize=7, color=CLAY, ha="center", weight="bold")
    w = 3.72; e = (b[0] - 3500, 0, b[2] + 1500, 0); h_ = (e[2] - e[0]) * 2.02 / w; cy = (b[1] + b[3]) / 2; e = (e[0], cy - h_ / 2, e[2], cy + h_ / 2); B = fig.add_axes([1.95 / 5.8, 3.62 / H, w / 5.8, 2.02 / H]); im, cm = relief(L, e, 60); B.imshow(im, extent=(e[0], e[2], e[1], e[3]), zorder=0); gpd.GeoSeries([box(*e).difference(C.geometry.iloc[0])]).plot(ax=B, color="white", alpha=.55, lw=0, zorder=1)
    q = gpd.read_file(f"{L.T}/supermap_out/H6_StreamLines.shp").to_crs(UTM).clip(C); [q[q.StreamOrde == o].plot(ax=B, color=RIVER, lw=lw, zorder=2) for o, lw in [(3, .5), (4, .9), (5, 1.5)]]; C.boundary.plot(ax=B, color="black", lw=.9, zorder=3); furniture(B, e, 10, at=(.035, .06), north=(.955, .86)); grat(B, e, .1, nd=1)
    ext = around(L, 5750, 3350); c = fig.add_axes([.06, .24 / H, 5.42 / 5.8, 5.42 * 3350 / 5750 / H]); base(c, L, ext); B.add_patch(plt.Rectangle((ext[0], ext[1]), ext[2] - ext[0], ext[3] - ext[1], fc="none", ec=CLAY, lw=1.2, zorder=6)); B.text(ext[2] + 700, ext[1] - 900, "c", fontsize=7, color=CLAY, weight="bold", va="top", zorder=6)
    off = {"S1": (60, 190, "left"), "S2": (170, -20, "left"), "S3": (130, 150, "left")}
    for s, p in L.pt.items(): k, m = STATION[s]; c.plot(p.x, p.y, m, ms=8, mfc=k, mec="white", mew=1, zorder=7); c.text(p.x + off[s][0], p.y + off[s][1], s, fontsize=9, weight="bold", ha=off[s][2], va="center", zorder=8, path_effects=HALO)
    flow(c, L, "S1", 1500, (-150, 250)); furniture(c, ext, 1); grat(c, ext, .01)
    ca = fig.add_axes([3.55 / 5.8, 3.82 / H, .95 / 5.8, .07 / H]); cb = fig.colorbar(plt.cm.ScalarMappable(cmap=cm, norm=plt.Normalize(0, 2950)), cax=ca, orientation="horizontal", ticks=[0, 1000, 2000]); ca.tick_params(labelsize=6, length=1.5, width=.4, pad=1); cb.outline.set_linewidth(.4); ca.set_title("Elevation (m)", fontsize=6.5, pad=2)
    c.legend(handles=[plt.Line2D([], [], color=STATION[s][0], marker=STATION[s][1], ls="", ms=6, mec="white", label=f"{s}, {ROLE[s]}") for s in ("S1", "S2", "S3")] + [plt.Line2D([], [], color=RIVER, lw=2.2, label="Kabacan River"), plt.Line2D([], [], color="#BBBBBB", lw=1.2, label="Road")], loc="lower right", fontsize=7, frameon=True, fancybox=False, edgecolor="black", framealpha=1, borderpad=.5).get_frame().set_linewidth(.5)
    for x, y, t in [(.0, 5.64, "a"), (1.55 / 5.8, 5.64, "b"), (.0, 3.36, "c")]: fig.text(x, y / H, t, fontsize=9, weight="bold", va="center")
    return fig


def riparian(L):
    base_rc(); ext = around(L, 6700, 3700, cx=(L.pt["S1"].x + L.pt["S3"].x) / 2 + 480); fig, ax = plt.subplots(figsize=(5.8, 3.2)); fig.subplots_adjust(0.045, 0.07, 0.996, 0.994); base(ax, L, ext, roads=False)
    R = [("Reference reach, 1.50 km", L.at["S1"] - 1500, L.at["S1"], LEAF, None), ("Reach S1–S2, 4.28 km", L.at["S1"], L.at["S2"], GOLD, "////"), ("Reach S2–S3, 3.70 km", L.at["S2"], L.at["S3"], CLAY, "....")]; H = []
    for n, a, b, c, h in R:
        gpd.GeoSeries([substring(L.line, a, b).buffer(100, cap_style=2)]).plot(ax=ax, fc=c, ec="white", alpha=.72, hatch=h, lw=.4, zorder=2.5); H.append(plt.Rectangle((0, 0), 1, 1, fc=c, ec="white", hatch=h, alpha=.8, label=n))
    for s, p in L.pt.items(): c, m = STATION[s]; ax.plot(p.x, p.y, m, ms=9, mfc=c, mec="white", mew=1.2, zorder=7); ax.text(p.x + 120, p.y + 170, s, fontsize=9, weight="bold", zorder=8, path_effects=HALO)
    furniture(ax, ext, 1, at=(.03, .05)); grat(ax, ext, .01); ax.legend(handles=H, loc="lower right", fontsize=7.5, frameon=True, fancybox=False, facecolor="white", edgecolor="black", framealpha=1, title="100 m riparian strip", title_fontsize=7.5, borderpad=.6); return fig


def wqi_weeks(L, wk, dates):
    """One panel per week, two to a row, so eight weeks still fit on a page."""
    base_rc(); weeks = sorted(wk.week.unique()); rows = -(-len(weeks) // 2); ext = around(L, 5900, 2750); pw = 2.72; ph = pw * 2750 / 5900; H = rows * (ph + .06) + .78
    fig = plt.figure(figsize=(5.8, H)); off = {"S1": (-250, 520), "S2": (0, 660), "S3": (900, 60)}
    cls = lambda v: "Excellent" if v <= 50 else "Good" if v <= 100 else "Poor" if v <= 200 else "Very poor" if v <= 300 else "Unsuitable"
    for i, w in enumerate(weeks):
        r, c = divmod(i, 2); last = i + 2 >= len(weeks); ax = fig.add_axes([(.2 + c * (pw + .1)) / 5.8, 1 - (r + 1) * (ph + .06) / H, pw / 5.8, ph / H]); base(ax, L, ext, roads=False, soft=.2)
        ax.text(.02, .955, "abcdefgh"[i], transform=ax.transAxes, fontsize=9, weight="bold", va="top", zorder=9, path_effects=HALO); ax.text(.075, .945, f"Week {w}, {dates[w]}", transform=ax.transAxes, fontsize=7.5, va="top", zorder=9, path_effects=HALO)
        for s, p in L.pt.items():
            v = wk[(wk.week == w) & (wk.station == s)].WQI.iloc[0]; ax.scatter(p.x, p.y, s=v * .36, c=CLASS[cls(v)], edgecolors=NAVY, linewidths=.8, zorder=6); ax.text(p.x + off[s][0], p.y + off[s][1], f"{s}: {v:.0f}", fontsize=7, ha="center", va="center", zorder=7, bbox=dict(boxstyle="square,pad=0.2", fc="white", ec="black", lw=.5))
        furniture(ax, ext, 1, at=(.03, .07), north=(.955, .86) if i == 0 else None); grat(ax, ext, .02, x=last, y=c == 0)
    shown = [k for k in CLASS if k in {cls(v) for v in wk.WQI}]
    fig.legend(handles=[plt.Line2D([], [], marker="o", ls="", mfc=CLASS[k], mec=NAVY, ms=7, label=k) for k in shown], loc="lower center", ncol=len(shown), fontsize=7.5, frameon=False, title="WQI class (circle area proportional to the WQI)", title_fontsize=7.5, bbox_to_anchor=(.5, 0)); return fig


def profile(G):
    """Elevation, land cover and topsoil clay of the catchment above S1 (folder G: dem_utm, worldcover_2021, soil_clay_*.tif, catchment_S1, rivers_catchment)."""
    base_rc(); C = gpd.read_file(f"{G}/catchment_S1.gpkg").to_crs(UTM); C = C[(C.area / 1e6).between(600, 750)]; b = C.total_bounds; ext = (b[0] - 3500, b[1] - 1500, b[2] + 1200, b[3] + 1500); W_, H_ = ext[2] - ext[0], ext[3] - ext[1]; rv = gpd.read_file(f"{G}/rivers_catchment.gpkg").to_crs(UTM); L2 = Layers.__new__(Layers); L2.T = G
    ph = 3.75 * H_ / W_; H = 3 * ph + 1.0; fig = plt.figure(figsize=(5.8, H)); mask = gpd.GeoSeries([box(*ext).difference(C.union_all())])
    z = L2.raster("dem_utm.tif", ext, 60)[0]; cm = LinearSegmentedColormap.from_list("h", ["#7FA66B", "#C9CF96", "#EADFC6", "#D2AE7E", "#A77B57", "#8B6E63", "#F5F2EC"]); A = LightSource(315, 45).shade(np.nan_to_num(z), cmap=cm, vert_exag=1.5, dx=60, dy=60, blend_mode="soft", vmin=0, vmax=2950)
    with rasterio.open(f"{G}/worldcover_2021.tif") as s:
        w, h = int(W_ / 60), int(H_ / 60); lc = np.zeros((h, w), "uint8"); reproject(rasterio.band(s, 1), lc, dst_transform=rasterio.transform.from_bounds(*ext, w, h), dst_crs=f"EPSG:{UTM}", resampling=Resampling.nearest)
    LC = {10: ("Tree cover", "#5E8C61"), 30: ("Grassland", "#D9CF7A"), 40: ("Cropland", "#E0A458"), 50: ("Built-up", "#A8382C"), 80: ("Open water", RIVER)}; B = np.ones((h, w, 3)) * .93
    for k, (_, c) in LC.items(): B[lc == k] = plt.matplotlib.colors.to_rgb(c)
    cl = sum(L2.raster(f"soil_clay_{d}.tif", ext, 125)[0] * t for d, t in [("0-5cm", 5), ("5-15cm", 10), ("15-30cm", 15)]) / 30 / 10; cl = np.where(cl < 5, np.nan, cl); cs = LinearSegmentedColormap.from_list("c", ["#F7F1E3", "#D9A66B", "#8B4A2B"]); inside = cl[np.isfinite(cl)]; print("clay %", np.nanmin(inside).round(1), np.nanmax(inside).round(1))
    ims = []
    for i, (im, t, kw) in enumerate([(A, "Elevation", {}), (B, "Land cover", {}), (cl, "Soil clay content, 0–30 cm", dict(cmap=cs, vmin=25, vmax=50))]):
        ax = fig.add_axes([.06, 1 - ((i + 1) * (ph + .27)) / H, 3.75 / 5.8, ph / H]); ims.append(ax.imshow(im, extent=(ext[0], ext[2], ext[1], ext[3]), zorder=0, interpolation="nearest", **kw)); mask.plot(ax=ax, color="white", alpha=.7, lw=0, zorder=1)
        rv.plot(ax=ax, color=RIVER if i != 1 else "#DCEAF4", lw=.45, zorder=2); C.boundary.plot(ax=ax, color=NAVY, lw=1.2, zorder=3); p = gpd.GeoSeries([Point(ST["S1"][:2])], crs=4326).to_crs(UTM).iloc[0]; ax.plot(p.x, p.y, "o", ms=6.5, mfc=RIVER, mec="white", mew=1, zorder=5); ax.text(p.x, p.y + 1500, "S1", fontsize=8, weight="bold", ha="center", path_effects=HALO, zorder=6)
        furniture(ax, ext, 10, at=(.03, .05), north=(.96, .88) if i == 0 else None); grat(ax, ext, .1, x=i == 2, nd=1); ax.text(-.045, 1.03, "abc"[i], transform=ax.transAxes, fontsize=10, weight="bold", va="bottom"); ax.text(0, 1.03, t, transform=ax.transAxes, fontsize=8.5, weight="normal", va="bottom")
    X = 4.3 / 5.8
    for i, (lab, tk) in {0: ("Elevation (m)", [0, 1000, 2000]), 2: ("Clay (%)", [25, 35, 45])}.items():
        y = 1 - ((i + 1) * (ph + .27) - ph * .62) / H; ca = fig.add_axes([X, y, 1.2 / 5.8, .1 / H]); fig.colorbar(plt.cm.ScalarMappable(cmap=cm if i == 0 else cs, norm=plt.Normalize(0, 2950) if i == 0 else plt.Normalize(25, 50)), cax=ca, orientation="horizontal", ticks=tk).outline.set_visible(False); ca.tick_params(labelsize=7, length=2); ca.set_title(lab, fontsize=7.5, loc="left", pad=3)
    fig.legend(handles=[plt.Rectangle((0, 0), 1, 1, fc=c, label=n) for n, c in LC.values()], loc="center left", bbox_to_anchor=(X - .015, 1 - (2 * (ph + .27) - ph * .5) / H), fontsize=7.5, frameon=False, handlelength=1.2)
    fig.legend(handles=[plt.Line2D([], [], color=RIVER, lw=1, label="Rivers"), plt.Line2D([], [], color=NAVY, lw=1.4, label="Catchment")], loc="center left", bbox_to_anchor=(X - .015, 1 - ((ph + .27) - ph * .22) / H), fontsize=7.5, frameon=False, handlelength=1.2); return fig


def basin(L):
    base_rc(); C = gpd.read_file(f"{L.T}/Catchment_S3.shp").to_crs(UTM); b = C.total_bounds; ext = (b[0] - 4200, b[1] - 1800, b[2] + 1200, b[3] + 1800); W_, H_ = ext[2] - ext[0], ext[3] - ext[1]
    fig, ax = plt.subplots(figsize=(5.8, 5.5 * H_ / W_ + .68)); fh = fig.get_figheight(); fig.subplots_adjust(0.045, .66 / fh, 0.994, .995); z = L.raster("raw/dem_hydro_wide.tif", ext, 40)[0]; z = np.where(z < -50, np.nan, z)
    cm = LinearSegmentedColormap.from_list("h", ["#7FA66B", "#C9CF96", "#EADFC6", "#D2AE7E", "#A77B57", "#8B6E63", "#F5F2EC"]); rgb = LightSource(315, 45).shade(np.nan_to_num(z), cmap=cm, vert_exag=1.5, dx=40, dy=40, blend_mode="soft", vmin=0, vmax=2950); ax.imshow(rgb, extent=(ext[0], ext[2], ext[1], ext[3]), zorder=0)
    gpd.GeoSeries([box(*ext).difference(C.geometry.iloc[0])]).plot(ax=ax, color="white", alpha=.62, lw=0, zorder=1); s = gpd.read_file(f"{L.T}/supermap_out/H6_StreamLines.shp").to_crs(UTM).clip(C)
    H = [plt.Line2D([], [], color=NAVY, lw=1.4, label="Catchment")]
    for o, lw in [(2, .5), (3, .9), (4, 1.5), (5, 2.3)]: s[s.StreamOrde == o].plot(ax=ax, color=RIVER, lw=lw, zorder=2); H.append(plt.Line2D([], [], color=RIVER, lw=lw, label=f"Order {o}"))
    C.boundary.plot(ax=ax, color=NAVY, lw=1.4, zorder=3)
    for k, p in L.pt.items(): c, m = STATION[k]; ax.plot(p.x, p.y, m, ms=6.5, mfc=c, mec="white", mew=.9, zorder=5)
    ax.text(L.pt["S2"].x + 200, L.pt["S2"].y - 1700, "S3, S2, S1", fontsize=8, weight="normal", ha="center", va="top", path_effects=HALO, zorder=6); pass
    furniture(ax, ext, 10, at=(.03, .05), north=(.965, .9)); grat(ax, ext, .1, nd=1); lg = fig.legend(handles=H, loc="lower left", ncol=5, fontsize=7.5, frameon=False, bbox_to_anchor=(0.0, 0), columnspacing=1, handletextpad=.4, handlelength=1.6)
    ca = fig.add_axes([.66, .3 / fh, .3, .1 / fh]); cb = fig.colorbar(plt.cm.ScalarMappable(cmap=cm, norm=plt.Normalize(0, 2950)), cax=ca, orientation="horizontal", ticks=[0, 1000, 2000]); cb.ax.tick_params(labelsize=7, length=2, pad=1.5); cb.outline.set_visible(False); ca.text(1.02, .4, "m", transform=ca.transAxes, fontsize=7.5, va="center"); return fig


if __name__ == "__main__":
    L = Layers(sys.argv[1]); out = sys.argv[2] if len(sys.argv) > 2 else "figures"; wk = pd.read_csv(os.path.join(HERE, "..", "data", "station_week_WQI.csv"))
    g = pd.read_csv(os.path.join(HERE, "..", "data", "field_readings.csv"), parse_dates=["date"]).groupby("week").date.agg(["min", "max"])
    dates = {w: f"{a.day} {a:%B}" if a == b else f"{a.day}–{b.day} {b:%B}" if a.month == b.month else f"{a.day} {a:%b}–{b.day} {b:%b}" for w, a, b in g.itertuples()}
    for n, f in [("fig02_study_area", lambda: study_area(L)), ("fig05_riparian", lambda: riparian(L)), ("fig17_wqi_map", lambda: wqi_weeks(L, wk, dates)), ("fig18_catchment", lambda: basin(L))]:
        fig = f(); fig.savefig(f"{out}/{n}.png", dpi=300); plt.close(fig); print(n)
    if len(sys.argv) > 3:   # folder with the catchment rasters
        fig = profile(sys.argv[3]); fig.savefig(f"{out}/fig04_catchment_profile.png", dpi=300)

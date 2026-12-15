"""Thesis maps (Chapter 3 and 4) for the Kabacan River WQI study, weeks 1-3."""
import glob as _glob, os, pathlib, shutil
import numpy as np, pandas as pd, geopandas as gpd, rasterio, matplotlib.pyplot as plt
from rasterio.windows import from_bounds
from matplotlib.ticker import MaxNLocator
from matplotlib.patches import Rectangle
from matplotlib.lines import Line2D
from matplotlib.colors import LightSource, LinearSegmentedColormap
from shapely.geometry import box
from shapely.ops import linemerge, substring, unary_union

U = '/mnt/user-data/uploads/'
OUT = 'thesis_v3'
os.makedirs(OUT, exist_ok=True)
TC = U + 'Kabacan_River_Twin/data/s2/TC_20261208.tif'
riv = gpd.read_file(U + 'WQI_Thesis_Revision/kabacan_river.gpkg').to_crs(4326)
ext_lines = gpd.read_file('/home/claude/v3/s1_ext.gpkg')          # [0] S1 -> digitized start, [1] 1.5 km above S1
st = gpd.read_file('/home/claude/v3/sampling_stations_field_dec2026_v3.gpkg').set_index('station')
roads = gpd.read_file(U + 'Kabacan_River_Twin/data/context/Roads_OSM.shp')
streams = gpd.read_file(U + 'Kabacan_River_Twin/data/supermap_out/H6_StreamLines.shp')
catch = gpd.read_file(U + 'WQI_Thesis_Revision/gis/catchment_S1_wgs84.gpkg')
wk = pd.read_csv('/home/claude/v3/station_week_WQI.csv')
river_all = pd.concat([riv[['geometry']], ext_lines.to_crs(4326)[['geometry']]])
KM = {'S1': 0.00, 'S2': 4.28, 'S3': 7.99}
ROLE = {'S1': 'S1 upstream reference', 'S2': 'S2 proposed intake', 'S3': 'S3 downstream'}
CLS = {'Excellent': '#1a9850', 'Good': '#91cf60', 'Poor': '#fee08b', 'Very poor': '#fc8d59', 'Unsuitable': '#d73027'}


def wcls(v):
    return 'Excellent' if v <= 50 else 'Good' if v <= 100 else 'Poor' if v <= 200 else 'Very poor' if v <= 300 else 'Unsuitable'


def readrgb(f, b):
    s = rasterio.open(f); w = from_bounds(*b, transform=s.transform); a = s.read(window=w).transpose(1, 2, 0)
    wt = s.window_transform(w); return a, (wt.c, wt.c + wt.a * a.shape[1], wt.f + wt.e * a.shape[0], wt.f)


def stretch(a):
    a = a.astype(float); o = np.zeros_like(a)
    for i in range(3):
        p1, p2 = np.percentile(a[..., i][a[..., i] > 0], [2, 98]); o[..., i] = np.clip((a[..., i] - p1) / (p2 - p1), 0, 1)
    return o ** 0.9


def grid_labels(ax):
    ax.tick_params(labelsize=7); ax.set_xlabel(''); ax.set_ylabel('')
    ax.xaxis.set_major_locator(MaxNLocator(4)); ax.yaxis.set_major_locator(MaxNLocator(4))
    ax.xaxis.set_major_formatter(plt.FuncFormatter(lambda v, _: f"{v:.3f}°E"))
    ax.yaxis.set_major_formatter(plt.FuncFormatter(lambda v, _: f"{v:.3f}°N"))


def scalebar(ax, x, y, km, lat=7.1):
    dx = km / (111.32 * np.cos(np.radians(lat))); h = dx * 0.035
    ax.add_patch(Rectangle((x - dx * 0.08, y - dx * 0.06), dx * 1.35, dx * 0.24, fc='white', ec='none', alpha=0.85))
    ax.add_patch(Rectangle((x, y), dx / 2, h, fc='k', ec='k', lw=0.5)); ax.add_patch(Rectangle((x + dx / 2, y), dx / 2, h, fc='w', ec='k', lw=0.5))
    for t, xx in [(0, x), (km / 2, x + dx / 2), (km, x + dx)]:
        ax.text(xx, y + h * 1.4, f"{t:g}", ha='center', va='bottom', fontsize=7)
    ax.text(x + dx * 1.05, y, 'km', fontsize=7, va='bottom')


def north(ax, x, y, s, color='k'):
    ax.annotate('N', xy=(x, y + s), xytext=(x, y), ha='center', va='top', fontsize=8, fontweight='bold', color=color,
                arrowprops=dict(arrowstyle='-|>', color=color, lw=1.3))


def map_stations():
    # Methods: fig2_v3.png
    # 1. Background: Sentinel-2 true colour of 8 December 2026 (2-98 percentile stretch).
    # 2. River centreline (digitized; east of the digitized line, the SuperMap stream line), OSM main roads.
    # 3. S2 and S3 from field GPS; S1 at the road crossing identified by the researcher (no GPS signal there).
    # 4. Distances are along the river centreline from S1.
    B = (124.822, 7.104, 124.874, 7.136)
    img, ext = readrgb(TC, B)
    fig, ax = plt.subplots(figsize=(6.3, 4.4), constrained_layout=True)
    ax.imshow(stretch(img), extent=ext)
    roads[roads.hw.isin(['primary', 'secondary', 'trunk', 'tertiary', 'unclassified'])].plot(ax=ax, color='#f2f2f2', lw=0.7, alpha=0.8)
    river_all.iloc[:2].plot(ax=ax, color='#38b6ff', lw=1.6)
    off = {'S1': (-0.0105, 0.0042), 'S2': (-0.0110, -0.0075), 'S3': (0.0040, 0.0035)}
    for s_, g in st.geometry.items():
        ax.plot(g.x, g.y, 'o', ms=8, mfc='#ffd400', mec='k', mew=1, zorder=5)
        ox, oy = off[s_]
        ax.annotate(f"{ROLE[s_]}\n{g.y:.5f}°N, {g.x:.5f}°E\nriver km {KM[s_]:.2f}", xy=(g.x, g.y), xytext=(g.x + ox, g.y + oy), fontsize=7,
                    bbox=dict(boxstyle='round,pad=0.3', fc='white', ec='0.3', lw=0.5, alpha=0.93),
                    arrowprops=dict(arrowstyle='-', lw=0.8, color='white'))
    ax.annotate('', xy=(124.8236, 7.1342), xytext=(124.8285, 7.1312), arrowprops=dict(arrowstyle='-|>', color='white', lw=1.4))
    ax.text(124.8262, 7.1340, 'flow', color='white', fontsize=7)
    ax.text(124.8240, 7.1062, 'Kabacan town proper', fontsize=7, bbox=dict(boxstyle='round,pad=0.2', fc='white', ec='none', alpha=0.85))
    ax.set_xlim(B[0], B[2]); ax.set_ylim(B[1], B[3]); grid_labels(ax)
    scalebar(ax, 124.8500, 7.1058, 1); north(ax, 124.8705, 7.1310, 0.0035, 'white')
    ax.text(0.995, 0.005, 'Imagery: Copernicus Sentinel-2, 8 Dec 2026', transform=ax.transAxes, fontsize=6.5, ha='right', va='bottom', color='white')
    fig.savefig(f'{OUT}/fig2_v3.png'); plt.close(fig)


def map_wqi():
    # Methods: figMap_v3.png
    # 1. Station-week WQI (weighted arithmetic method) of weeks 1-3 (week 3 = 14 Dec only) on the 8 Dec 2026 Sentinel-2 image.
    # 2. Circle colour = WQI class (Table 6); circle area proportional to WQI.
    B = (124.824, 7.106, 124.872, 7.132)
    img, ext = readrgb(TC, B); im = stretch(img) * 0.85
    fig, axs = plt.subplots(3, 1, figsize=(6.3, 7.6), constrained_layout=True)
    lo = {'S1': (0.0, -0.0040), 'S2': (-0.0050, 0.0035), 'S3': (0.0055, 0.0020)}
    for ax, w, t in zip(axs, [1, 2, 3], ['Week 1 (Dec 2)', 'Week 2 (Dec 9–10)', 'Week 3* (Dec 14)']):
        ax.imshow(im, extent=ext); river_all.iloc[:2].plot(ax=ax, color='#38b6ff', lw=1.0)
        for s_, g in st.geometry.items():
            v = wk[(wk.week == w) & (wk.station == s_)].WQI.iloc[0]
            ax.scatter(g.x, g.y, s=v * 0.45, c=CLS[wcls(v)], edgecolors='k', linewidths=0.7, zorder=3)
            ax.text(g.x + lo[s_][0], g.y + lo[s_][1], f"{s_} {v:.0f}", fontsize=7, ha='center', va='center',
                    bbox=dict(boxstyle='round,pad=0.15', fc='white', ec='none', alpha=0.85))
        ax.set_xlim(B[0], B[2]); ax.set_ylim(B[1], B[3]); ax.set_xticks([]); ax.set_yticks([]); ax.set_xlabel(''); ax.set_ylabel(''); ax.set_title(t, loc='left', fontsize=8)
    scalebar(axs[2], 124.8590, 7.1080, 1)
    fig.legend(handles=[Line2D([], [], marker='o', ls='', mfc=CLS[k], mec='k', ms=7, label=k) for k in ['Poor', 'Very poor', 'Unsuitable']],
               loc='outside lower center', ncol=3, frameon=False, title='WQI class (circle area proportional to WQI)', title_fontsize=7, fontsize=7)
    fig.savefig(f'{OUT}/figMap_v3.png', dpi=220); plt.close(fig)


def map_basin():
    # Methods: figBasin_v3.png
    # 1. 30-m DEM of the catchment with hillshade (sun azimuth 315°, altitude 45°), coloured by elevation; area outside the catchment greyed.
    # 2. Stream network and Strahler order from the SuperMap iDesktopX hydrology tools (stream threshold 3000 cells); orders 2-5 shown.
    # 3. Catchment above S1 delineated with GRASS r.watershed (about 674 km²).
    B3 = (124.80, 6.96, 125.34, 7.215)
    s = rasterio.open(U + 'WQI_Thesis_Revision/gis/dem_catch_wgs.tif'); w = from_bounds(*B3, transform=s.transform)
    dem = s.read(1, window=w, boundless=True, fill_value=np.nan).astype(float); wt = s.window_transform(w); dem[dem < -100] = np.nan
    ext = (wt.c, wt.c + wt.a * dem.shape[1], wt.f + wt.e * dem.shape[0], wt.f)
    dx = abs(wt.a) * 111320 * np.cos(np.radians(7.1))
    cmap = LinearSegmentedColormap.from_list('hyp', ['#3a7d44', '#8fbf6a', '#e8e1a6', '#d9a66b', '#b07a4f', '#8c6a5a', '#f2f2f2'])
    dd = np.where(np.isnan(dem), np.nanmin(dem), dem)
    rgb = LightSource(azdeg=315, altdeg=45).shade(np.clip(dd, 0, 2950), cmap=cmap, vert_exag=2, dx=dx, dy=dx, blend_mode='soft', vmin=0, vmax=2950)
    rgb[np.isnan(dem)] = [1, 1, 1, 1]
    fig, ax = plt.subplots(figsize=(6.3, 3.6), constrained_layout=True)
    ax.imshow(rgb, extent=ext)
    gpd.GeoSeries([box(*B3).difference(catch.geometry.iloc[0])], crs=4326).plot(ax=ax, color='white', alpha=0.55, lw=0)
    ss = streams[streams.StreamOrde >= 2].clip(box(*B3))
    for o, lw in [(2, 0.35), (3, 0.7), (4, 1.1), (5, 1.7)]:
        ss[ss.StreamOrde == o].plot(ax=ax, color='#1f5fbf', lw=lw)
    catch.boundary.plot(ax=ax, color='#c0392b', lw=1.0); riv.plot(ax=ax, color='#1f5fbf', lw=1.7)
    for s_, g in st.geometry.items():
        ax.plot(g.x, g.y, 'o', ms=5, mfc='#ffd400', mec='k', mew=0.8, zorder=5)
    ax.annotate('Stations S1–S3', xy=(124.85, 7.118), xytext=(124.875, 7.19), fontsize=7, arrowprops=dict(arrowstyle='-', lw=0.6),
                bbox=dict(boxstyle='round,pad=0.2', fc='white', ec='0.4', lw=0.4))
    ax.text(125.24, 7.165, 'Mt. Apo slopes', fontsize=7, ha='center', bbox=dict(boxstyle='round,pad=0.15', fc='white', ec='none', alpha=0.8))
    ax.set_xlim(B3[0], B3[2]); ax.set_ylim(B3[1], B3[3]); grid_labels(ax)
    sm = plt.cm.ScalarMappable(cmap=cmap, norm=plt.Normalize(0, 2950)); cb = fig.colorbar(sm, ax=ax, shrink=0.75, pad=0.01)
    cb.set_label('Elevation (m)', fontsize=7); cb.ax.tick_params(labelsize=7)
    h = [Line2D([], [], color='#c0392b', lw=1, label='Catchment above the stations (about 674 km²)')] + \
        [Line2D([], [], color='#1f5fbf', lw=lw, label=f'Strahler order {o} (SuperMap)') for o, lw in [(2, 0.35), (3, 0.7), (4, 1.1), (5, 1.7)]]
    ax.legend(handles=h, loc='lower left', fontsize=6.5, frameon=True, framealpha=0.9, edgecolor='0.6')
    scalebar(ax, 125.20, 6.972, 10); north(ax, 125.325, 7.20, 0.03)
    fig.savefig(f'{OUT}/figBasin_v3.png', dpi=260); plt.close(fig)


def map_riparian():
    # Methods: figRip_v3.png
    # 1. 100-m strips on both banks of the river centreline, split at the station positions into three reaches.
    # 2. Upstream of the digitized centreline, the SuperMap stream line is used.
    # 3. Background: Sentinel-2 true colour of 8 December 2026.
    r32 = riv.to_crs(32651); dl = r32.geometry.union_all()
    dl = linemerge(dl) if dl.geom_type == 'MultiLineString' else dl
    st32 = st.to_crs(32651); e = ext_lines.geometry
    s1s2 = unary_union([e.iloc[0], substring(dl, 0, dl.project(st32.geometry['S2']))])
    s2s3 = substring(dl, dl.project(st32.geometry['S2']), dl.project(st32.geometry['S3']))
    reach = [('Reference reach (1.50 km)', e.iloc[1], '#4daf4a'), ('Reach S1–S2 (4.28 km)', s1s2, '#ff7f00'), ('Reach S2–S3 (3.70 km)', s2s3, '#e41a1c')]
    B = (124.822, 7.104, 124.882, 7.136)
    img, ext = readrgb(TC, B)
    fig, ax = plt.subplots(figsize=(6.3, 3.8), constrained_layout=True)
    ax.imshow(stretch(img) * 0.9, extent=ext); hh = []
    for k, g, c in reach:
        gpd.GeoSeries([g.buffer(100)], crs=32651).to_crs(4326).plot(ax=ax, color=c, alpha=0.5, lw=0)
        hh.append(Rectangle((0, 0), 1, 1, fc=c, alpha=0.6, label=k))
    river_all.plot(ax=ax, color='#38b6ff', lw=1.0)
    for s_, g in st.geometry.items():
        ax.plot(g.x, g.y, 'o', ms=7, mfc='#ffd400', mec='k', mew=1, zorder=5)
        ax.text(g.x + 0.0008, g.y + 0.0015, s_, fontsize=8, fontweight='bold', color='white')
    ax.legend(handles=hh, loc='lower left', fontsize=7, frameon=True, framealpha=0.92, facecolor='white', edgecolor='0.5',
              title='100-m riparian strips', title_fontsize=7)
    ax.set_xlim(B[0], B[2]); ax.set_ylim(B[1], B[3]); grid_labels(ax); scalebar(ax, 124.8660, 7.1058, 1)
    fig.savefig(f'{OUT}/figRip_v3.png'); plt.close(fig)


if __name__ == '__main__':
    map_stations(); map_wqi(); map_basin(); map_riparian()

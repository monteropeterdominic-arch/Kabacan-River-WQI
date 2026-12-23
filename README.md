# Kabacan River WQI

Data and code for the undergraduate thesis **"Water Quality Index (WQI)-Based Assessment and Machine Learning Classification of Water Source Suitability in the Kabacan River at the University of Southern Mindanao"** (Peter Dominic C. Montero, BS Civil Engineering, University of Southern Mindanao, Kabacan, Cotabato).

> **Status:** field sampling in progress (weeks 1–3 of 8, December 2026). All results here are interim.

**Interactive 3D water-quality twin:** https://monteropeterdominic-arch.github.io/Kabacan-River-WQI/

## Why

The Kabacan Water District is considering the Kabacan River as a raw-water source for the municipality of Kabacan, with a proposed intake beside the USM campus. This study measures the river at three stations and asks which reach is the most suitable intake site. It is done under a memorandum of agreement with the Kabacan Water District.

## Study design

- 3 stations on the Kabacan River (S1 upstream road crossing, S2 at the proposed Kabacan Water District intake beside the USM campus, S3 downstream).
- 8 weeks × 5 readings per station per week, spread over 3 days (AM/PM).
- Parameters: pH, turbidity (NTU), total dissolved solids (mg/L), dissolved oxygen (mg/L), electrical conductivity (µS/cm), plus water temperature.
- Weighted arithmetic WQI against PNSDW 2017 / DAO 2016-08 limits (pH 8.5, turbidity 5 NTU, TDS 600 mg/L, DO 5 mg/L, EC 900 µS/cm).
- Instruments calibrated by the Kabacan Water District; the turbidimeter is checked against 20, 100 and 1000 NTU standards.
- Statistics: two-way ANOVA (station + week), Kruskal–Wallis, Tukey HSD, Spearman correlation.
- Machine learning: Decision Tree and Random Forest classifying the WQI class, validated by leave-one-sampling-day-out (grouped) cross-validation, compared against a majority-class baseline and a turbidity-only rule.
- Sensitivity: tiered ±20% changes (pH ±0.5 unit) and scenario runs.

## Repository layout

| Folder | Contents |
|---|---|
| `data/` | `field_readings.csv` (raw field sheet transcription), `rain_daily.csv` (Open-Meteo daily rain at the station and upper catchment), `readings_with_wqi.csv`, `station_week_WQI.csv`, ML performance tables |
| `analysis/` | `wqi_analysis.py` (WQI, statistics, ML, sensitivity), `ml_review.py` (nested CV, baselines, confidence intervals), `robustness.py` (WQI uncertainty), `stats_visit.py` (visit-level tests), `ml_checks.py` (learning curves, permutation tests, baselines), `maps.py`, `schematics.py` and `result_figures.py` (thesis figures) |
| `figures/` | Thesis figures (station map, WQI map, basin, riparian reaches, parameters, rainfall, WQI, ML); `thesis/` holds the 20 figures of the manuscript. What changed and why: `IMPROVEMENTS.md` |
| `gis/` | Sampling station positions (EPSG:4326) and the S1 reach |
| `docs/` | The interactive 3D twin (three.js + Leaflet), published with GitHub Pages from the `gh-pages` branch |

## Reproduce

```bash
pip install pandas numpy scipy statsmodels scikit-learn matplotlib
python analysis/wqi_analysis.py data/field_readings.csv data/rain_daily.csv
python analysis/ml_review.py data/readings_with_wqi.csv
python analysis/robustness.py data/field_readings.csv
python analysis/stats_visit.py data/field_readings.csv
python analysis/ml_checks.py data/readings_with_wqi.csv   # slow: more than ten minutes
```

## Data notes

- Station 1 had no mobile signal; its position is the road crossing identified on the map and satellite imagery.
- Week-1 reading 5 at each station is a laboratory turbidity value; all others are field turbidimeter readings (`turb_source`).
- The WQI covers physico-chemical parameters only; microbiological quality and heavy metals are outside the study's scope (see the thesis Scope and Limitations). Any source would be treated before use.
- Rows with a `flag` value are transcription checks pending confirmation against the paper sheets.

## Tools

QGIS, SuperMap iDesktopX (Strahler stream network), GRASS `r.water.outlet` (station catchments), Copernicus GLO-30 DEM, Sentinel-2, ESA WorldCover 2021, OpenStreetMap, Open-Meteo.

## License

Data and code © 2026 Peter Dominic C. Montero. Please cite the thesis if you use them.

## Home-screen widget (Android)

`android-widget/` holds a small Android app whose home-screen widget shows the river map with the three stations colored by WQI, turbidity, pH, DO or TDS (buttons 1–5). It reads `data/station_week_WQI.csv` from this repo about every 12 hours and keeps working offline. GitHub Actions builds the APK on each change; download the newest `KabacanWQI-widget.apk` from **Releases**.

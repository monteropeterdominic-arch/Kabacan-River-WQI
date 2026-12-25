# Kabacan River WQI

Data and code for the undergraduate thesis **"Water Quality Index (WQI)-Based Assessment and Machine Learning Classification of Water Source Suitability in the Kabacan River at the University of Southern Mindanao"** (Peter Dominic C. Montero, BS Civil Engineering, University of Southern Mindanao, Kabacan, Cotabato).

> **Status:** field sampling in progress (weeks 1–4 of 8, 60 of 120 readings, 2–23 December 2026). **All results here are preliminary.**

**Interactive 3D water-quality twin:** https://monteropeterdominic-arch.github.io/Kabacan-River-WQI/

## Results so far (preliminary)

WQI of each station and week, weighted arithmetic method; a higher value means worse water. Classes: Excellent to 50, Good to 100, Poor to 200, Very poor to 300, Unsuitable above 300.

| Station | Week 1 | Week 2 | Week 3 | Week 4 | Mean |
|---|---|---|---|---|---|
| S1, upstream | 127.9 Poor | 224.1 Very poor | 204.8 Very poor | 173.0 Poor | **182.4** Poor |
| S2, proposed intake | 127.7 Poor | 288.6 Very poor | 235.5 Very poor | 212.2 Very poor | **216.0** Very poor |
| S3, downstream | 127.0 Poor | 244.7 Very poor | 165.9 Poor | 154.2 Poor | **172.9** Poor |

- Turbidity was above the 5 NTU limit in all 60 readings and makes up about 81% of the index. The other four parameters were within their limits.
- S3 looks most suitable so far and S2 least. S1 and S3 are too close to separate, and on the station-weeks the difference among stations is possible but not confirmed (p = 0.008 in the mixed model, 0.045 on the means, 0.105 in the Friedman test).
- The models classify the WQI only when they are given turbidity, because the class is calculated mostly from it.

## Why

The Kabacan Water District is considering the Kabacan River as a raw-water source for the municipality of Kabacan, with a proposed intake beside the USM campus. This study measures the river at three stations and asks which reach is the most suitable intake site. It is done under a memorandum of agreement with the Kabacan Water District.

## Study design

- 3 stations on the Kabacan River (S1 upstream road crossing, S2 at the proposed Kabacan Water District intake beside the USM campus, S3 downstream).
- 8 weeks × 5 readings per station per week, spread over 3 days (AM/PM).
- Parameters: pH, turbidity (NTU), total dissolved solids (mg/L), dissolved oxygen (mg/L), electrical conductivity (µS/cm), plus water temperature.
- Weighted arithmetic WQI against PNSDW 2017 / DAO 2016-08 limits (pH 8.5, turbidity 5 NTU, TDS 600 mg/L, DO 5 mg/L, EC 900 µS/cm).
- Instruments calibrated by the Kabacan Water District; the turbidimeter is checked against 20, 100 and 1000 NTU standards.
- Statistics: two-way ANOVA (station + week), Kruskal–Wallis, Tukey HSD, Spearman correlation.
- Machine learning: Decision Tree and Random Forest classifying the WQI class, validated by leave-one-sampling-day-out (grouped) cross-validation, compared against a majority-class baseline, a turbidity-only rule and the limits solved from the WQI formula. `weekly_analysis.py` also keeps whole station-weeks and whole weeks together and compares that with treating every reading as independent.
- Sensitivity: tiered ±20% changes (pH ±0.5 unit) and scenario runs.

## Repository layout

| Folder | Contents |
|---|---|
| `data/` | `field_readings.csv` (raw field sheet transcription), `rain_daily.csv` (Open-Meteo daily rain at the station and upper catchment), `readings_with_wqi.csv`, `station_week_WQI.csv`, ML performance tables |
| `analysis/` | `wqi_analysis.py` (WQI, statistics, ML, sensitivity), `ml_review.py` (nested CV, baselines, confidence intervals), `robustness.py` (WQI uncertainty), `stats_visit.py` (visit-level tests, and the sampling day as a block), `ml_checks.py` (learning curves, permutation tests, baselines), `weekly_analysis.py` (data check, ranking and ways of splitting the data, for each new week), `thesis_tables.py` (every Chapter 4 table), `twin_data.py` (data of the 3D twin), `maps.py`, `schematics.py` and `result_figures.py` (thesis figures) |
| `figures/` | Thesis figures (station map, WQI map, basin, riparian reaches, parameters, rainfall, WQI, ML); `thesis/` holds the 20 figures of the manuscript, weeks 1–4. The files directly in `figures/` are earlier drafts from weeks 1–3, drawn before the S2 correction of 25 December. What changed and why: `IMPROVEMENTS.md` |
| `gis/` | Sampling station positions (EPSG:4326) and the S1 reach |
| `docs/` | The interactive 3D twin (three.js + Leaflet), published with GitHub Pages from the `gh-pages` branch |

## Reproduce

```bash
pip install pandas numpy scipy statsmodels scikit-learn matplotlib
mkdir -p results && cd results
python ../analysis/wqi_analysis.py ../data/field_readings.csv ../data/rain_daily.csv
python ../analysis/ml_review.py readings_with_wqi.csv                 # a few minutes
python ../analysis/robustness.py ../data/field_readings.csv
python ../analysis/stats_visit.py ../data/field_readings.csv
python ../analysis/ml_checks.py readings_with_wqi.csv                 # slow: about an hour on two cores with four weeks
python ../analysis/thesis_tables.py ../data/field_readings.csv ../data/rain_daily.csv . thesis_tables.json
python ../analysis/weekly_analysis.py ../data/field_readings.csv ../data/rain_daily.csv weekly
```

### Adding a week

1. Add the rows to `data/field_readings.csv` and the days to `data/rain_daily.csv` (it must reach the day before the last visit).
2. Run the commands above. No script names a week, so nothing in the code has to change.
3. Copy `readings_with_wqi.csv`, `station_week_WQI.csv` and `ml_nested_*` to `data/`, and the `robust_*`, `stats_visit.csv`, `stats_day.csv` and other `ml_*` tables to `data/uncertainty/`.
4. Run `python analysis/twin_data.py` for the twin and the figure scripts for the figures.

The first five scripts are also printed in Appendix E of the manuscript.

## Data notes

- Station 1 had no mobile signal; its position is the road crossing identified on the map and satellite imagery.
- Week-1 reading 5 at each station is a laboratory turbidity value; all others are field turbidimeter readings (`turb_source`).
- The WQI covers physico-chemical parameters only; microbiological quality and heavy metals are outside the study's scope (see the thesis Scope and Limitations). Any source would be treated before use.
- Rows with a `flag` value are readings still to be confirmed on the paper sheets (7 rows, all in week 3). None of them changes the order of the stations.
- Rain is the Open-Meteo forecast archive, a model estimate. `rain_station_mm` is the grid cell at the stations (7.135 N, 124.844 E). `rain_upper_mm` is the mean of three cells over the upper catchment (7.065 N 125.194 E, 7.135 N 125.148 E, 7.135 N 125.224 E). `rain_catch_mean_mm` is the mean of six points inside the catchment.
- 25 December 2026: weeks 3 and 4 were completed, and nine digits misread from the photographed sheets were corrected (weeks 1–3). The largest is the DO of S3 on 14 December, 09:00: 6.1 mg/L, not 4.1.
- 25 December 2026: the five turbidity readings of S2 in week 3 (14 to 16 December) were corrected. Two readings of a test on a muddy puddle had been entered by mistake. The values are 34.6, 29.3, 30.7, 19.5 and 15.0 NTU; before, the file had 76.4, 61.6, 34.6, 29.3 and 30.7. Every result was computed again.

## Tools

QGIS, SuperMap iDesktopX (Strahler stream network), GRASS `r.water.outlet` (station catchments), Copernicus GLO-30 DEM, Sentinel-2, ESA WorldCover 2021, OpenStreetMap, Open-Meteo.

## License

Data and code © 2026 Peter Dominic C. Montero. Please cite the thesis if you use them.

## Home-screen widget (Android)

`android-widget/` holds a small Android app whose home-screen widget shows the river map with the three stations colored by WQI, turbidity, pH, DO or TDS (buttons 1–5). It reads `data/station_week_WQI.csv` from this repo about every 12 hours and keeps working offline. GitHub Actions builds the APK on each change; download the newest `KabacanWQI-widget.apk` from **Releases**.

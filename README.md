# Kabacan River WQI

Data and code for the undergraduate thesis **"Water Quality Index (WQI)-Based Assessment and Machine Learning Classification of Water Source Suitability in the Kabacan River at the University of Southern Mindanao"** (Peter Dominic C. Montero, BS Civil Engineering, University of Southern Mindanao, Kabacan, Cotabato).

> **Status:** field sampling in progress (weeks 1–3 of 8, December 2026). All results here are interim.

## Study design

- 3 stations on the Kabacan River (S1 upstream road crossing, S2 near the USM campus, S3 downstream).
- 8 weeks × 5 readings per station per week, spread over 3 days (AM/PM).
- Parameters: pH, turbidity (NTU), total dissolved solids (mg/L), dissolved oxygen (mg/L), electrical conductivity (µS/cm), plus water temperature.
- Weighted arithmetic WQI against PNSDW 2017 / DAO 2016-08 limits (pH 8.5, turbidity 5 NTU, TDS 600 mg/L, DO 5 mg/L, EC 900 µS/cm).
- Statistics: two-way ANOVA (station + week), Kruskal–Wallis, Tukey HSD, Spearman correlation.
- Machine learning: Decision Tree and Random Forest classifying the WQI class, validated by leave-one-sampling-day-out (grouped) cross-validation, compared against a majority-class baseline and a turbidity-only rule.
- Sensitivity: tiered ±20% changes (pH ±0.5 unit) and scenario runs.

## Repository layout

| Folder | Contents |
|---|---|
| `data/` | `field_readings.csv` (raw field sheet transcription), `rain_daily.csv` (Open-Meteo daily rain at the station and upper catchment), `readings_with_wqi.csv`, `station_week_WQI.csv`, ML performance tables |
| `analysis/` | `wqi_analysis.py` (WQI, statistics, ML, sensitivity), `ml_review.py` (nested CV, baselines, confidence intervals), `maps.py` (map figures) |
| `figures/` | Thesis figures (station map, WQI map, basin, riparian reaches, parameters, rainfall, WQI, ML) |
| `gis/` | Sampling station positions (EPSG:4326) and the S1 reach |

## Reproduce

```bash
pip install pandas numpy scipy statsmodels scikit-learn matplotlib
python analysis/wqi_analysis.py data/field_readings.csv data/rain_daily.csv
python analysis/ml_review.py data/readings_with_wqi.csv
```

## Data notes

- Station 1 had no mobile signal; its position is the road crossing identified on the map and satellite imagery.
- Week-1 reading 5 at each station is a laboratory turbidity value; all others are field turbidimeter readings (`turb_source`).
- Rows with a `flag` value are transcription checks pending confirmation against the paper sheets.

## Tools

QGIS, SuperMap iDesktopX (Strahler stream network), GRASS `r.water.outlet` (station catchments), Copernicus GLO-30 DEM, Sentinel-2, Open-Meteo.

## License

Data and code © 2026 Peter Dominic C. Montero. Please cite the thesis if you use them.

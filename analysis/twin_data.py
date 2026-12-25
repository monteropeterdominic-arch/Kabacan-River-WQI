"""Rebuild docs/data.js, the data behind the 3D twin, from the CSV files in data/.

Usage: python analysis/twin_data.py
Run it after wqi_analysis.py and ml_review.py. The page takes the weeks, dates and counts from this file.
"""
import json, os
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__)); D = os.path.join(HERE, "..", "data"); OUT = os.path.join(HERE, "..", "docs", "data.js")
STATIONS = [dict(id="S1", name="Upstream road crossing", lon=124.8673, lat=7.11445), dict(id="S2", name="Near USM (proposed intake)", lon=124.843628, lat=7.115984), dict(id="S3", name="Downstream", lon=124.829036, lat=7.127178)]
rd = lambda x, k=3: round(float(x), k)

w = pd.read_csv(f"{D}/station_week_WQI.csv"); r = pd.read_csv(f"{D}/readings_with_wqi.csv"); a = pd.read_csv(f"{D}/rain_daily.csv"); m = pd.read_csv(f"{D}/ml_nested_results.csv"); e = json.load(open(f"{D}/ml_nested_extra.json"))
dash = lambda s: "–" if s in ("-", "–") else s
data = dict(
    stations=STATIONS,
    weeks=[dict(week=int(x.week), station=x.station, **{p: rd(getattr(x, p)) for p in ("pH", "turbidity", "TDS", "DO", "EC", "temp")}, n=int(x.n), WQI=rd(x.WQI), WQI_class=x.WQI_class) for x in w.itertuples()],
    readings=[dict(date=x.date, time=x.time, week=int(x.week), st=x.station, pH=x.pH, EC=x.EC, TDS=x.TDS, DO=x.DO, turb=x.turbidity, temp=x.temp, wqi=rd(x.WQI, 1), cls=x.WQI_class) for x in r.itertuples()],
    rain=[dict(d=x.date, up=x.rain_upper_mm, st=x.rain_station_mm) for x in a.itertuples()],
    ml=[dict(model=x.model, set=dash(x.set), correct=int(x.correct), **{k: rd(getattr(x, k)) for k in ("acc", "boot_lo", "boot_hi", "prec", "rec", "f1", "acc_week")}) for x in m.itertuples()],
    cm={"|".join([k.split("|")[0], dash(k.split("|")[1])]): v for k, v in e["cm"].items()}, chance=rd(e["chance"]))
open(OUT, "w", encoding="utf-8").write("const DATA=" + json.dumps(data, ensure_ascii=False, separators=(",", ":")) + ";\n")
print(len(data["weeks"]), "station-weeks,", len(data["readings"]), "readings,", len(data["rain"]), "rain days")

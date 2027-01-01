"""ERA5 (NSF NCAR AWS arsivi) noktalarindan Istanbul icin gunluk FWI uretir.

Kullanim: python src/build_istanbul_fwi.py <npz_klasoru>
npz dosyalari src/download_era5_istanbul.py ile indirilir.
Ogle = 10 UTC (29E icin yerel gunes ogleni ~ 10 UTC, Turkiye saatiyle 13:00).
Yagis = onceki gun 10 UTC - bugun 10 UTC toplami.
"""
import glob
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import fwi  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "data/fire_danger"
LATS, LONS = [41.25, 41.0], [28.75, 29.0, 29.25, 29.5, 29.75]
# ERA5 kara-deniz maskesi (kara orani); yalnizca > 0.5 hucreler kullanilir.
LSM = np.array([[0.749, 0.631, 0.496, 0.421, 0.358], [0.433, 0.620, 0.513, 0.769, 0.824]])
NOON_UTC = 10
EPOCH = pd.Timestamp("1900-01-01")


def load(folder, code):
    parts = []
    for path in sorted(glob.glob(f"{folder}/{code}_*.npz")):
        z = np.load(path)
        a = z["a"].reshape(-1, 2, 5)
        parts.append(pd.DataFrame(a.reshape(len(a), -1), index=EPOCH + pd.to_timedelta(z["t"].ravel(), unit="h")))
    s = pd.concat(parts).sort_index()
    assert s.index.is_unique and s.notna().all().all(), code
    assert (np.diff(s.index.values) == np.timedelta64(1, "h")).all(), f"{code}: eksik saat"
    return s


def rh(t, td):
    e = lambda x: np.exp(17.625 * x / (243.04 + x))  # noqa: E731
    return (100 * e(td) / e(t)).clip(0, 100)


def main(folder):
    t, td = load(folder, "128_167_2t") - 273.15, load(folder, "128_168_2d") - 273.15
    wind = np.hypot(load(folder, "128_165_10u"), load(folder, "128_166_10v")) * 3.6
    rain = (load(folder, "128_142_lsp") + load(folder, "128_143_cp")).clip(lower=0) * 1000
    rain24 = rain.rolling(24).sum()
    noon = [x for x in t.index if x.hour == NOON_UTC and x in rain24.index and rain24.loc[x].notna().all()]
    rows, check = [], []
    for c in range(10):
        if LSM.ravel()[c] <= 0.5:
            continue
        w = pd.DataFrame({"T_C": t.loc[noon, c], "RH": rh(t.loc[noon, c], td.loc[noon, c]),
                          "Wind_kmh": wind.loc[noon, c], "Rain24_mm": rain24.loc[noon, c]})
        seq = list(zip([d.month for d in noon], w.T_C, w.RH, w.Wind_kmh, w.Rain24_mm))
        res = np.array(fwi.run(seq))
        alt = np.array(fwi.run(seq, d0=300.0, p0=50.0))  # baslangic degerine duyarlilik
        check.append(pd.Series(abs(res - alt)[:, 5], index=noon))
        w[["FFMC", "DMC", "DC", "ISI", "BUI", "FWI"]] = res
        w.insert(0, "Lat", LATS[c // 5]); w.insert(1, "Lon", LONS[c % 5])
        rows.append(w.assign(Date=[d.date() for d in noon]))
    df = pd.concat(rows)
    df = df[pd.to_datetime(df.Date).dt.year == 2025]
    OUT.mkdir(parents=True, exist_ok=True)
    df.set_index("Date").round(3).to_csv(OUT / "istanbul_fwi_2025_cells.csv")
    g = df.groupby("Date")
    day = g[["T_C", "RH", "Wind_kmh", "Rain24_mm", "FFMC", "DMC", "DC", "ISI", "BUI", "FWI"]].mean()
    day["FWI_cell_min"], day["FWI_cell_max"] = g.FWI.min(), g.FWI.max()
    day["FWI_class"] = pd.cut(day.FWI, [-1, 5.2, 11.2, 21.3, 38, 50, 1e9], right=False,
                              labels=["very_low", "low", "moderate", "high", "very_high", "extreme"])
    assert len(day) == 365, len(day)
    day.round(3).to_csv(OUT / "istanbul_fwi_2025_daily.csv")
    d = pd.concat(check, axis=1).max(axis=1)
    print("baslangic duyarliligi (FWI farki, ay maks):")
    print(d.groupby(d.index.strftime("%Y-%m")).max().round(3).to_string())


if __name__ == "__main__":
    main(sys.argv[1])

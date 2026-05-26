"""
Extract WOA18 T-S profiles for the four major water masses.
Outputs:
  data/woa18_profiles.csv  — depth profiles at representative locations
  data/woa18_ts.csv        — T-S pairs (all depths) for T-S diagram

Water mass formation locations:
  SAMW  — Subantarctic Mode Water       (~40-50°S, multiple longitudes)
  AAIW  — Antarctic Intermediate Water  (~50-55°S, Subantarctic Front)
  NADW  — North Atlantic Deep Water     (Labrador Sea + Nordic Seas)
  AABW  — Antarctic Bottom Water        (Weddell Sea + Ross Sea)
"""

import warnings
warnings.filterwarnings("ignore")

import numpy as np
import netCDF4 as nc
import csv
from pathlib import Path

OUT = Path(__file__).parent / "data"
OUT.mkdir(exist_ok=True)

WOA_T = ("https://www.ncei.noaa.gov/thredds-ocean/dodsC/ncei/woa/temperature"
         "/decav/1.00/woa18_decav_t00_01.nc")
WOA_S = ("https://www.ncei.noaa.gov/thredds-ocean/dodsC/ncei/woa/salinity"
         "/decav/1.00/woa18_decav_s00_01.nc")

# Representative locations per water mass
# Format: (lat, lon, label_short)
LOCATIONS = {
    "SAMW": [
        (-42, -15,  "Atlántico SE"),
        (-45,  55,  "Índico S"),
        (-45, 145,  "Pacífico SO"),
        (-40, -100, "Pacífico SE"),
    ],
    "AAIW": [
        (-52, -50,  "Drake W"),
        (-50, -20,  "Atlántico S"),
        (-50,  30,  "Índico SO"),
        (-50, 170,  "Pacífico S"),
    ],
    "NADW": [
        ( 57, -52,  "Mar de Labrador"),
        ( 65,  -5,  "Mar de Noruega"),
        ( 60, -40,  "Atlántico N"),
        ( 40, -40,  "Atlántico Mid N"),
    ],
    "AABW": [
        (-72, -40,  "Mar de Weddell"),
        (-70, -30,  "Weddell E"),
        (-75, 170,  "Mar de Ross"),
        (-65,  20,  "Océano Austral E"),
    ],
}

# Depth range to extract per water mass (min_depth, max_depth in metres)
DEPTH_RANGE = {
    "SAMW": (0,    1500),
    "AAIW": (0,    2000),
    "NADW": (0,    5000),
    "AABW": (0,    5500),
}


def nearest_idx(arr, val):
    return int(np.argmin(np.abs(arr - val)))


print("Conectando a WOA18 temperatura …")
ds_t = nc.Dataset(WOA_T)
lat_grid = ds_t["lat"][:]
lon_grid = ds_t["lon"][:]
depth     = ds_t["depth"][:]
t_full    = ds_t["t_an"][0, :, :, :]   # (depth, lat, lon)
ds_t.close()
print("  temperatura OK")

print("Conectando a WOA18 salinidad …")
ds_s = nc.Dataset(WOA_S)
s_full = ds_s["s_an"][0, :, :, :]
ds_s.close()
print("  salinidad OK")

rows_profiles = []
rows_ts       = []

for wm, locs in LOCATIONS.items():
    d_min, d_max = DEPTH_RANGE[wm]
    depth_mask = (depth >= d_min) & (depth <= d_max)
    depth_sel  = depth[depth_mask]

    for (lat_pt, lon_pt, region) in locs:
        ilat = nearest_idx(lat_grid, lat_pt)
        ilon = nearest_idx(lon_grid, lon_pt)

        t_prof = np.ma.filled(t_full[depth_mask, ilat, ilon], np.nan)
        s_prof = np.ma.filled(s_full[depth_mask, ilat, ilon], np.nan)

        for iz, z in enumerate(depth_sel):
            t_val = t_prof[iz]
            s_val = s_prof[iz]
            if np.isnan(t_val) or np.isnan(s_val):
                continue

            row = {
                "water_mass":  wm,
                "region":      region,
                "lat":         round(float(lat_grid[ilat]), 1),
                "lon":         round(float(lon_grid[ilon]), 1),
                "depth_m":     float(z),
                "temperature": round(float(t_val), 3),
                "salinity":    round(float(s_val), 3),
            }
            rows_profiles.append(row)
            rows_ts.append(row)

# ── Write profiles CSV ──────────────────────────────────────────
profile_fields = ["water_mass","region","lat","lon","depth_m","temperature","salinity"]
with open(OUT / "woa18_profiles.csv", "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=profile_fields)
    w.writeheader()
    w.writerows(rows_profiles)
print(f"\nPerfiles guardados: {OUT / 'woa18_profiles.csv'} ({len(rows_profiles)} filas)")

# ── Quick summary ───────────────────────────────────────────────
print("\nResumen por masa de agua:")
for wm in LOCATIONS:
    subset = [r for r in rows_profiles if r["water_mass"] == wm]
    ts = [(r["temperature"], r["salinity"]) for r in subset]
    temps = [t for t,s in ts]
    sals  = [s for t,s in ts]
    print(f"  {wm}: {len(subset)} puntos  "
          f"T=[{min(temps):.2f}, {max(temps):.2f}]°C  "
          f"S=[{min(sals):.3f}, {max(sals):.3f}]psu")

print("\nListo.")

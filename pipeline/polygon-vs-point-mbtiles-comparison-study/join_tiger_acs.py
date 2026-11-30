#!/usr/bin/env python3
"""Join a TIGER shapefile to an ACS 5-year CSV on GEOID.

data.census.gov CSVs have a header row, then two non-data rows (labels, and
often a national summary). Those are skipped. GEO_ID like 1400000US06001400100
is matched to TIGER GEOID 06001400100.

Writes only geometry and the estimate column (default B01003_001E).

  python pipeline/polygon-vs-point-mbtiles-comparison-study/join_tiger_acs.py tl_2025_06_tract.shp ACSDT5Y2024.B01003.csv ca_tracts.geojsonl
  tippecanoe -P -zg -o ca_tracts.mbtiles ca_tracts.geojsonl
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import geopandas as gpd
import pandas as pd

# Header is row 1; skip the label row and the following non-data row.
ACS_SKIPROWS = [1, 2]


def acs_geoid(geo_id: pd.Series) -> pd.Series:
    extracted = geo_id.astype(str).str.extract(r"US(\d+)$", expand=False)
    return extracted.where(extracted.notna(), geo_id.astype(str))


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("shapefile", type=Path, help="TIGER shapefile (.shp)")
    parser.add_argument("csv", type=Path, help="ACS 5-year CSV from data.census.gov")
    parser.add_argument(
        "output",
        type=Path,
        help="Output path: .geojsonl (tippecanoe) or .geojson (FeatureCollection)",
    )
    parser.add_argument(
        "--column",
        default="B01003_001E",
        help="Estimate column (default B01003_001E, total population)",
    )
    args = parser.parse_args()

    for path in (args.shapefile, args.csv):
        if not path.exists():
            print(f"not found: {path}", file=sys.stderr)
            return 1

    polygons = gpd.read_file(args.shapefile)
    if "GEOID" not in polygons.columns:
        print(f"shapefile has no GEOID: {list(polygons.columns)}", file=sys.stderr)
        return 1

    table = pd.read_csv(args.csv, encoding="utf-8-sig", skiprows=ACS_SKIPROWS)
    if "GEO_ID" not in table.columns:
        print(f"csv has no GEO_ID: {list(table.columns)}", file=sys.stderr)
        return 1
    if args.column not in table.columns:
        print(f"csv has no column {args.column!r}: {list(table.columns)}", file=sys.stderr)
        return 1

    estimates = pd.DataFrame({
        "GEOID": acs_geoid(table["GEO_ID"]),
        args.column: pd.to_numeric(table[args.column], errors="coerce"),
    })
    estimates = estimates.dropna(subset=["GEOID"])
    estimates["GEOID"] = estimates["GEOID"].astype(str)
    estimates = estimates.drop_duplicates("GEOID", keep="first")

    polygons["GEOID"] = polygons["GEOID"].astype(str)
    joined = polygons[["GEOID", "geometry"]].merge(estimates, on="GEOID", how="left")
    missing = int(joined[args.column].isna().sum())
    if missing:
        print(f"warning: {missing:,} of {len(joined):,} polygons have no {args.column}", file=sys.stderr)

    out = joined[["geometry", args.column]]
    if out.crs is not None and out.crs.to_epsg() != 4326:
        out = out.to_crs("EPSG:4326")

    args.output.parent.mkdir(parents=True, exist_ok=True)
    suffix = args.output.suffix.lower()
    driver = "GeoJSONSeq" if suffix in {".geojsonl", ".json", ".ldjson", ".geojsons"} else "GeoJSON"
    out.to_file(args.output, driver=driver)
    print(f"wrote {len(out):,} features ({driver}) → {args.output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

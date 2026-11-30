#!/usr/bin/env python3
"""Scatter random points inside polygons from a GeoJSONL file.

Each polygon gets about (estimate / k) points. Sampling is uniform in
EPSG:6933 (equal-area), then written back as WGS84 Point features.

  python pipeline/polygon-vs-point-mbtiles-comparison-study/points_in_polygons.py tracts.geojsonl dots.geojsonl --column B01003_001E --k 40 --seed 1
  tippecanoe -P -zg -o dots.mbtiles --drop-densest-as-needed dots.geojsonl

Uses GeoPandas GeoSeries.sample_points (Shapely 2). That is rejection /
grid sampling inside the polygon, not ArcGIS.
"""

from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path

import geopandas as gpd
from numpy.random import default_rng
from shapely.geometry import mapping, shape
from shapely.geometry.base import BaseGeometry

EQUAL_AREA = "EPSG:6933"


def n_dots(value: float, k: float, rng) -> int:
    """E[n] = value / k (integer count plus a Bernoulli remainder)."""
    if not math.isfinite(value) or value <= 0 or k <= 0:
        return 0
    q = value / k
    n = int(math.floor(q))
    if rng.random() < (q - n):
        n += 1
    return n


def iter_points(geom: BaseGeometry, n: int, rng) -> list:
    if n <= 0 or geom is None or geom.is_empty:
        return []
    series = gpd.GeoSeries([geom], crs="EPSG:4326").to_crs(EQUAL_AREA)
    sampled = series.sample_points(size=n, rng=rng)
    world = sampled.to_crs("EPSG:4326").iloc[0]
    if world is None or world.is_empty:
        return []
    if world.geom_type == "Point":
        return [world]
    return list(world.geoms)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path, help="Polygon GeoJSONL from join_tiger_acs.py")
    parser.add_argument("output", type=Path, help="Point GeoJSONL")
    parser.add_argument("--column", default="B01003_001E", help="Count column")
    parser.add_argument("--k", type=float, required=True, help="People (or count) per dot")
    parser.add_argument("--seed", type=int, default=1, help="RNG seed")
    args = parser.parse_args()

    if not args.input.exists():
        print(f"not found: {args.input}", file=sys.stderr)
        return 1
    if args.k <= 0:
        print("--k must be positive", file=sys.stderr)
        return 1

    rng = default_rng(args.seed)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    n_poly = 0
    n_pts = 0
    skipped = 0

    with args.input.open(encoding="utf-8") as src, args.output.open("w", encoding="utf-8") as dst:
        for line in src:
            line = line.strip()
            if not line:
                continue
            feat = json.loads(line)
            props = feat.get("properties") or {}
            if args.column not in props:
                skipped += 1
                continue
            geom = shape(feat["geometry"])
            n = n_dots(float(props[args.column]), args.k, rng)
            n_poly += 1
            for pt in iter_points(geom, n, rng):
                dst.write(json.dumps({
                    "type": "Feature",
                    "properties": {},
                    "geometry": mapping(pt),
                }, separators=(",", ":")) + "\n")
                n_pts += 1

    print(f"polygons {n_poly:,}  points {n_pts:,}  skipped {skipped:,} → {args.output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

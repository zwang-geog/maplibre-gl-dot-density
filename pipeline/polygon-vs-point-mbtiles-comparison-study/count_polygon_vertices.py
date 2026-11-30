#!/usr/bin/env python3
"""Count polygon features and vertices in a shapefile (or any GeoPandas-readable file).

Use this for the point-tiles vs polygon-tiles size comparison:
dots ≈ count / k, vertices ≈ what this script prints. Points tend to be
smaller when (count / k) is well below the vertex count.

  python pipeline/polygon-vs-point-mbtiles-comparison-study/count_polygon_vertices.py path/to/file.shp
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import geopandas as gpd


def rings_of(geom):
    if geom is None or geom.is_empty:
        return
    kind = geom.geom_type
    if kind == "Polygon":
        yield geom.exterior.coords
        for interior in geom.interiors:
            yield interior.coords
    elif kind == "MultiPolygon":
        for part in geom.geoms:
            yield from rings_of(part)
    elif kind == "GeometryCollection":
        for part in geom.geoms:
            yield from rings_of(part)


def polygon_parts(geom) -> int:
    if geom is None or geom.is_empty:
        return 0
    kind = geom.geom_type
    if kind == "Polygon":
        return 1
    if kind == "MultiPolygon":
        return len(geom.geoms)
    if kind == "GeometryCollection":
        return sum(polygon_parts(part) for part in geom.geoms)
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("path", type=Path, help="Shapefile (.shp) or other vector file")
    args = parser.parse_args()
    if not args.path.exists():
        print(f"not found: {args.path}", file=sys.stderr)
        return 1

    frame = gpd.read_file(args.path)
    n_features = len(frame)
    n_parts = 0
    n_rings = 0
    n_coords = 0
    n_vertices = 0
    skipped = 0

    for geom in frame.geometry:
        parts = polygon_parts(geom)
        if parts == 0:
            skipped += 1
            continue
        n_parts += parts
        for ring in rings_of(geom):
            n_rings += 1
            coords = list(ring)
            n = len(coords)
            n_coords += n
            closed = n >= 2 and coords[0] == coords[-1]
            n_vertices += (n - 1) if closed else n

    print(f"file              {args.path}")
    print(f"features          {n_features:,}")
    print(f"polygon parts     {n_parts:,}")
    print(f"rings (holes too) {n_rings:,}")
    print(f"vertices          {n_vertices:,}  (closing point of each ring omitted)")
    print(f"coords stored     {n_coords:,}  (including closing duplicates)")
    if skipped:
        print(f"non-polygon rows  {skipped:,}")
    if n_features:
        print(f"vertices / feature {n_vertices / n_features:,.1f}")
    if n_parts:
        print(f"vertices / part    {n_vertices / n_parts:,.1f}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

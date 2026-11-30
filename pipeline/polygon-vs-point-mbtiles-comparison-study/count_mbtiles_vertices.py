#!/usr/bin/env python3
"""Count coordinate vertices stored in an MBTiles vector tileset.

Walks every zoom (or a single zoom) via tippecanoe-decode. Each tile's
features are counted separately, so the same vertex copied at z9 and z10
is counted twice — that is “stored in the file,” not unique geography.

  python pipeline/polygon-vs-point-mbtiles-comparison-study/count_mbtiles_vertices.py ca_tracts_pop_2024.mbtiles
  python pipeline/polygon-vs-point-mbtiles-comparison-study/count_mbtiles_vertices.py ca_tracts_pop_2024.mbtiles --zoom 10
"""

from __future__ import annotations

import argparse
import json
import sqlite3
import subprocess
import sys
from pathlib import Path


def ring_vertices(coords) -> int:
    n = len(coords)
    if n >= 2 and coords[0] == coords[-1]:
        return n - 1
    return n


def count_coordinates(geom: dict) -> int:
    kind = geom.get("type")
    coords = geom.get("coordinates")
    if kind == "Point":
        return 1
    if kind in ("MultiPoint", "LineString"):
        return len(coords)
    if kind in ("Polygon", "MultiLineString"):
        return sum(ring_vertices(ring) for ring in coords)
    if kind == "MultiPolygon":
        return sum(ring_vertices(ring) for poly in coords for ring in poly)
    if kind == "GeometryCollection":
        return sum(count_coordinates(g) for g in geom.get("geometries", []))
    return 0


def walk_features(obj: dict):
    kind = obj.get("type")
    if kind == "Feature":
        yield obj
        return
    if kind == "FeatureCollection":
        for child in obj.get("features") or []:
            yield from walk_features(child)


def decode_zoom(mbtiles: Path, z: int) -> dict:
    raw = subprocess.check_output(
        ["tippecanoe-decode", "-z", str(z), "-Z", str(z), str(mbtiles)],
        stderr=subprocess.DEVNULL,
    )
    return json.loads(raw)


def zoom_range(mbtiles: Path) -> tuple[int, int]:
    uri = f"file:{mbtiles}?mode=ro"
    with sqlite3.connect(uri, uri=True) as db:
        vals = dict(
            db.execute(
                "SELECT name, value FROM metadata WHERE name IN ('minzoom', 'maxzoom')"
            )
        )
    return int(vals["minzoom"]), int(vals["maxzoom"])


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mbtiles", type=Path)
    parser.add_argument("--zoom", type=int, default=None, help="Only this zoom (default: all)")
    args = parser.parse_args()
    if not args.mbtiles.exists():
        print(f"not found: {args.mbtiles}", file=sys.stderr)
        return 1

    zmin, zmax = zoom_range(args.mbtiles)
    zooms = [args.zoom] if args.zoom is not None else list(range(zmin, zmax + 1))
    total_v = 0
    total_f = 0
    print(f"file {args.mbtiles}  zoom {zmin}–{zmax}")
    for z in zooms:
        fc = decode_zoom(args.mbtiles, z)
        feats = list(walk_features(fc))
        v = sum(count_coordinates(f["geometry"]) for f in feats if f.get("geometry"))
        total_v += v
        total_f += len(feats)
        print(f"  z{z:2d}  features {len(feats):8,}  vertices {v:12,}")
    print(f"sum     features {total_f:8,}  vertices {total_v:12,}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

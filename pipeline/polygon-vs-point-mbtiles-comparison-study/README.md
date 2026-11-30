# Polygon vs point MBTiles comparison

Scripts for the California ACS 2024 population experiment: polygon vector tiles vs baked-point tiles, archive size, and the equilibrium people-per-dot k*.

Write-up: [Adding a dot density layer on a Mapbox or MapLibre map: polygon vs point tiles](https://medium.com/@zifanw9/adding-a-dot-density-layer-on-a-mapbox-or-maplibre-map-polygon-vs-point-tiles-b4cda3b57897)

Run commands from the **repository root** unless noted. Needs Python 3 with GeoPandas (join, sample, source vertex counts), matplotlib (plot), and [tippecanoe](https://github.com/felt/tippecanoe) on `PATH` (`tippecanoe`, `tippecanoe-decode`).

## Scripts

| Script | Role |
| --- | --- |
| `count_polygon_vertices.py` | Vertices in a shapefile (TIGER source, not the tileset). |
| `join_tiger_acs.py` | Join TIGER geometry to an ACS CSV on GEOID; write GeoJSONL. |
| `points_in_polygons.py` | Sample about `value / k` points per polygon (equal-area). |
| `count_mbtiles_vertices.py` | Vertices (or point coordinates) **stored** in an MBTiles pyramid. |
| `plot_tileset_size.py` | Figure 3: k* bands in the (P, V) plane. Writes `fig3_kstar_P_V.png` here. |

## Workflow

**1. Source vertex count** (optional, for comparison with V in the tileset):

```
python pipeline/polygon-vs-point-mbtiles-comparison-study/count_polygon_vertices.py path/to/tl_2024_06_tract.shp
```

**2. Join ACS population to tracts** (`B01003_001E` by default):

```
python pipeline/polygon-vs-point-mbtiles-comparison-study/join_tiger_acs.py \
  tl_2024_06_tract.shp ACSDT5Y2024.B01003-Data.csv ca_tracts_pop_2024.geojsonl
```

**3. Polygon MBTiles** (same zoom span as the article, shared-border simplification):

```
tippecanoe -P \
  --no-feature-limit --no-tile-size-limit \
  --no-tiny-polygon-reduction \
  --detect-shared-borders \
  -Z0 -z10 \
  --layer=tracts \
  -o ca_tracts_pop_2024.mbtiles \
  ca_tracts_pop_2024.geojsonl
```

Add `--no-line-simplification` for the “no simplify” marker on Figure 3.

**4. Point MBTiles** at people-per-dot k (example k = 40), then tippecanoe with `--drop-rate=2` so each zoom-out keeps about half the points:

```
python pipeline/polygon-vs-point-mbtiles-comparison-study/points_in_polygons.py \
  ca_tracts_pop_2024.geojsonl ca_tracts_pop_2024_dot_40.geojsonl --k 40

tippecanoe -P \
  --no-feature-limit --no-tile-size-limit \
  --drop-rate=2 \
  --maximum-zoom=g \
  --layer=dots \
  -o ca_tracts_pop_2024_dot_40_r2.mbtiles \
  ca_tracts_pop_2024_dot_40.geojsonl
```

**5. Stored vertices V** in the polygon archive (sum over every zoom; clipped copies counted separately):

```
python pipeline/polygon-vs-point-mbtiles-comparison-study/count_mbtiles_vertices.py ca_tracts_pop_2024.mbtiles
```

Calibrate α = point-MBTiles-bytes / N_points and β = polygon-MBTiles-bytes / V. For the article’s California tracts recipe, α ≈ 7.75 and β ≈ 2.08. Then k* = (α × P) / (β × V) with P from the ACS table total.

**6. Figure 3** (edit α, β, P, and markers in the script if you recalibrate):

```
python pipeline/polygon-vs-point-mbtiles-comparison-study/plot_tileset_size.py
```

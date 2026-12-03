#!/usr/bin/env python3
"""Validate a candidate polygon boundary and create clipped 500m/1km grids."""
import argparse
from pathlib import Path
import geopandas as gpd
from shapely.geometry import box
import pandas as pd

def make_grid(boundary, spacing_m):
    minx, miny, maxx, maxy = boundary.total_bounds
    xs = range(int(minx // spacing_m * spacing_m), int(maxx // spacing_m * spacing_m) + spacing_m, spacing_m)
    ys = range(int(miny // spacing_m * spacing_m), int(maxy // spacing_m * spacing_m) + spacing_m, spacing_m)
    rows = []
    for x in xs:
        for y in ys:
            rows.append(box(x, y, x + spacing_m, y + spacing_m))
    grid = gpd.GeoDataFrame({"cell_id": [f"{spacing_m}_{i:07d}" for i in range(len(rows))]}, geometry=rows, crs=boundary.crs)
    # Keep cells that intersect the boundary; clip to the boundary for exact edge geometry.
    grid = gpd.overlay(grid, boundary[["geometry"]], how="intersection", keep_geom_type=True)
    grid["cell_area_km2"] = grid.geometry.area / 1_000_000
    return grid

def main():
    p = argparse.ArgumentParser()
    p.add_argument("--boundary", required=True)
    p.add_argument("--name", required=True)
    p.add_argument("--expected-area-km2", type=float, default=None)
    p.add_argument("--outdir", default="data/processed")
    a = p.parse_args()
    out = Path(a.outdir); out.mkdir(parents=True, exist_ok=True)

    gdf = gpd.read_file(a.boundary)
    if gdf.empty:
        raise SystemExit("Boundary file is empty.")
    if gdf.crs is None:
        raise SystemExit("Boundary CRS missing. Assign the correct source CRS before proceeding.")
    gdf = gdf.to_crs("EPSG:32644")
    gdf = gdf[gdf.geometry.notna()].copy()
    gdf["geometry"] = gdf.geometry.make_valid()
    gdf = gdf.dissolve()
    area = gdf.geometry.area.sum() / 1_000_000
    print(f"Boundary: {a.name}")
    print(f"Computed planar area (EPSG:32644): {area:,.3f} km2")
    if a.expected_area_km2:
        delta = area - a.expected_area_km2
        pct = delta / a.expected_area_km2 * 100
        print(f"Stated area: {a.expected_area_km2:,.3f} km2; difference: {delta:+,.3f} km2 ({pct:+.3f}%)")
        print("NOTE: Area discrepancy is a review flag, not an automatic pass/fail; compare area method and legal geometry.")

    # Save normalised boundary
    bpath = out / f"{a.name}.gpkg"
    gdf.to_file(bpath, layer=a.name, driver="GPKG")
    for spacing in (500, 1000):
        grid = make_grid(gdf, spacing)
        grid["grid_size_m"] = spacing
        grid["boundary_id"] = a.name
        path = out / f"{a.name}_grid_{spacing}m.gpkg"
        grid.to_file(path, layer=f"grid_{spacing}m", driver="GPKG")
        print(f"Created {len(grid)} clipped grid cells: {path}")

if __name__ == "__main__":
    main()

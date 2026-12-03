#!/usr/bin/env python3
"""Inspect geometry validity, feature count, CRS and area for a downloaded boundary."""
import argparse
import geopandas as gpd
from pathlib import Path

p=argparse.ArgumentParser()
p.add_argument("file")
p.add_argument("--name", required=True)
p.add_argument("--expected-area-km2", type=float, default=None)
a=p.parse_args()
g=gpd.read_file(a.file)
print("name:",a.name)
print("features:",len(g))
print("source CRS:",g.crs)
print("geometry types:",g.geom_type.value_counts(dropna=False).to_dict())
print("null geometries:",int(g.geometry.isna().sum()))
print("invalid geometries:",int((~g.geometry.is_valid).sum()))
if g.crs is None: raise SystemExit("Missing CRS: stop; do not guess.")
g=g[g.geometry.notna()].to_crs("EPSG:32644")
d=g.dissolve()
area=float(d.area.sum()/1e6)
print(f"dissolved area EPSG:32644: {area:.3f} km2")
if a.expected_area_km2:
    diff=area-a.expected_area_km2
    print(f"stated area: {a.expected_area_km2:.3f}; delta: {diff:+.3f} km2 ({diff/a.expected_area_km2*100:+.3f}%)")
print("NOTE: This is a technical check, not legal certification.")

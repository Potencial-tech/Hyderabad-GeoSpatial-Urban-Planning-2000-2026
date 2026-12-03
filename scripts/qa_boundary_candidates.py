#!/usr/bin/env python3
"""Run geometry and attribute checks on acquired TGRAC candidate layers only."""
from __future__ import annotations

import csv
import json
from pathlib import Path

import geopandas as gpd
import pandas as pd
from shapely.ops import unary_union

ROOT = Path(__file__).resolve().parents[1]
INVENTORY_PATH = ROOT / "metadata" / "boundary_candidate_layer_inventory.csv"
OUTPUT_PATH = ROOT / "metadata" / "boundary_candidate_geometry_qa.csv"
AREA_CRS = "EPSG:32644"
KEY_FIELDS = ("vlgcd11", "DMV_Code", "DMV", "DMV_1991", "FID")
CATEGORICAL_FIELDS = ("Admin", "Type", "Level1", "TRU", "District", "Dist_Name")


def inspect_candidate(record: dict[str, str]) -> dict[str, str | int | float]:
    relative_files = [item for item in record.get("relative_files", "").split("|") if item]
    frames = [gpd.read_file(ROOT / item) for item in relative_files]
    if not frames:
        raise ValueError(f"no local geometry files for {record['source_id']}")
    geodata = gpd.GeoDataFrame(pd.concat(frames, ignore_index=True), crs=frames[0].crs)
    geometry = geodata.geometry
    empty_count = int(geometry.is_empty.sum())
    invalid_count = int((~geometry.is_valid).sum())
    geometry_types = geometry.geom_type.value_counts().to_dict()
    key_field = next((name for name in KEY_FIELDS if name in geodata.columns), "")
    duplicate_count = 0
    missing_key_count = 0
    if key_field:
        keys = geodata[key_field].astype("string").str.strip()
        missing_key_count = int(keys.isna().sum() + keys.eq("").sum())
        duplicate_count = int(keys[keys.notna() & keys.ne("")].duplicated().sum())

    category_summary = {}
    for field in CATEGORICAL_FIELDS:
        if field in geodata.columns:
            category_summary[field] = {
                str(key): int(value)
                for key, value in geodata[field].fillna("<missing>").astype(str).value_counts().items()
            }

    area_sum_km2 = ""
    union_area_km2 = ""
    overlap_excess_km2 = ""
    if not empty_count:
        metric_geometry = geodata.to_crs(AREA_CRS).geometry
        area_sum_km2 = float(metric_geometry.area.sum() / 1_000_000)
        if not invalid_count:
            union_area_km2 = float(unary_union(metric_geometry).area / 1_000_000)
            overlap_excess_km2 = max(0.0, area_sum_km2 - union_area_km2)

    advertised = int(record["advertised_feature_count"])
    return {
        "source_id": record["source_id"],
        "layer_name": record["layer_name"],
        "service_url": record["layer_url"],
        "candidate_feature_count": len(geodata),
        "advertised_feature_count": advertised,
        "feature_count_matches_service": len(geodata) == advertised,
        "crs": str(geodata.crs),
        "geometry_types_json": json.dumps(geometry_types, sort_keys=True),
        "empty_geometries": empty_count,
        "invalid_geometries": invalid_count,
        "geometry_validity_check": "PASS" if empty_count == 0 and invalid_count == 0 else "FAIL",
        "candidate_key_field": key_field,
        "candidate_key_missing_rows": missing_key_count,
        "duplicate_candidate_key_rows": duplicate_count,
        "area_sum_km2_epsg32644": area_sum_km2,
        "union_area_km2_epsg32644": union_area_km2,
        "overlap_excess_km2_epsg32644": overlap_excess_km2,
        "categorical_field_counts_json": json.dumps(category_summary, ensure_ascii=False, sort_keys=True),
        "certification_status": "NOT_CERTIFIED_CANDIDATE_ONLY",
        "limitation": "Geometry checks do not establish legal membership, source vintage, schedule completeness, or area reconciliation.",
    }


def main() -> None:
    if not INVENTORY_PATH.is_file():
        raise FileNotFoundError(f"candidate layer inventory is missing: {INVENTORY_PATH}")
    with INVENTORY_PATH.open("r", newline="", encoding="utf-8-sig") as stream:
        records = [row for row in csv.DictReader(stream) if row.get("geometry_downloaded", "").lower() == "true"]
    results = [inspect_candidate(record) for record in records]
    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    with OUTPUT_PATH.open("w", newline="", encoding="utf-8-sig") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(results[0]))
        writer.writeheader()
        writer.writerows(results)
    print(f"Inspected {len(results)} candidate layers; no boundary certification was made.")
    for row in results:
        print(
            f"{row['source_id']}: {row['candidate_feature_count']} features, "
            f"validity={row['geometry_validity_check']}, "
            f"sum-area={row['area_sum_km2_epsg32644']} km2"
        )
    print(f"Geometry QA summary: {OUTPUT_PATH}")


if __name__ == "__main__":
    main()

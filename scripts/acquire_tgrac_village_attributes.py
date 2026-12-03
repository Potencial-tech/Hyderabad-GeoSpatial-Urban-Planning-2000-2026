#!/usr/bin/env python3
"""Acquire attribute-only statewide village tables for candidate comparison."""
from __future__ import annotations

import csv
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parents[1]
OUTPUT_DIR = ROOT / "interim" / "boundaries" / "tgrac_attributes"
INVENTORY_PATH = ROOT / "metadata" / "tgrac_village_attribute_inventory.csv"
COMPARISON_PATH = ROOT / "metadata" / "tgrac_village_attribute_comparison.json"
USER_AGENT = "Hyderabad-GeoSpatial-Research/1.0 (public administrative attributes)"

LAYERS = (
    {
        "source_id": "TIS_VILLAGE_2011",
        "service": "TIS_Folder/Tank_Information_System/MapServer",
        "layer_id": 10,
        "fields": ("OBJECTID", "vlgcd11", "DMV", "VILLAGE_NAME", "MANDAL_NAME", "DISTRICT_NAME", "REVENUE_NAME"),
        "vintage_status": "2011-code field; exact geometry/legal vintage unverified",
    },
    {
        "source_id": "TIS_QUERY_VILLAGE",
        "service": "TIS_Folder/Tank_Information_System_Query/MapServer",
        "layer_id": 2,
        "fields": ("OBJECTID", "vlgcd11", "DMV", "VILLAGE_NAME", "MANDAL_NAME", "DISTRICT_NAME", "VILLAGE_NA", "MANDAL_NAM", "DISTRICT_N", "ULB_Mandal"),
        "vintage_status": "2011-code field; exact geometry/legal vintage unverified",
    },
    {
        "source_id": "LIS_ADMIN_VILLAGE",
        "service": "LIS_Folder/LandInformationSystem_Admin/MapServer",
        "layer_id": 2,
        "fields": ("FID", "DMV_1991", "District", "Mandal", "Village"),
        "vintage_status": "1991-code field; exact geometry/legal vintage unverified",
    },
)


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def request_json(session: requests.Session, url: str, params: dict) -> dict:
    response = session.get(url, params=params, timeout=(30, 180))
    response.raise_for_status()
    payload = response.json()
    if "error" in payload:
        raise RuntimeError(f"ArcGIS query failed: {payload['error']}")
    return payload


def acquire_layer(session: requests.Session, layer_config: dict) -> dict:
    layer_url = (
        "https://tgrac.telangana.gov.in/arcgis/rest/services/"
        f"{layer_config['service']}/{layer_config['layer_id']}"
    )
    query_url = f"{layer_url}/query"
    metadata = request_json(session, layer_url, {"f": "json"})
    source_count = int(
        request_json(
            session,
            query_url,
            {"where": "1=1", "returnCountOnly": "true", "f": "json"},
        )["count"]
    )
    fields = tuple(layer_config["fields"])
    object_id_field = metadata.get("objectIdField") or next(
        (
            field["name"]
            for field in metadata.get("fields", [])
            if field.get("type") == "esriFieldTypeOID"
        ),
        "OBJECTID",
    )
    object_ids = request_json(
        session,
        query_url,
        {"where": "1=1", "returnIdsOnly": "true", "f": "json"},
    ).get("objectIds") or []
    object_ids = sorted(int(object_id) for object_id in object_ids)
    if len(object_ids) != source_count:
        raise ValueError(f"ID count mismatch in {layer_config['source_id']}")
    seen_ids = set()
    rows = []
    for offset in range(0, source_count, 1000):
        batch = object_ids[offset : offset + 1000]
        where = f"{object_id_field} >= {batch[0]} AND {object_id_field} <= {batch[-1]}"
        payload = request_json(
            session,
            query_url,
            {
                "where": where,
                "outFields": ",".join(fields),
                "returnGeometry": "false",
                "orderByFields": object_id_field,
                "f": "json",
            },
        )
        features = payload.get("features") or []
        expected_batch_count = len(batch)
        if len(features) != expected_batch_count:
            raise ValueError(
                f"record count mismatch in {layer_config['source_id']}: "
                f"requested {expected_batch_count}, received {len(features)}"
            )
        for feature in features:
            attributes = feature.get("attributes", {})
            row = {field: attributes.get(field, "") for field in fields}
            object_id = str(row.get("OBJECTID") or row.get("FID") or "")
            if object_id in seen_ids:
                raise ValueError(f"duplicate object ID in {layer_config['source_id']}: {object_id}")
            seen_ids.add(object_id)
            rows.append(row)

    if len(rows) != source_count:
        raise ValueError(f"saved row count mismatch in {layer_config['source_id']}")
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    path = OUTPUT_DIR / f"{layer_config['source_id'].lower()}.csv"
    with path.open("w", newline="", encoding="utf-8-sig") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)

    return {
        "source_id": layer_config["source_id"],
        "provider": "Telangana State Remote Sensing Applications Centre (TGRAC)",
        "service_url": layer_url,
        "layer_name": metadata.get("name", ""),
        "geometry_type": metadata.get("geometryType", ""),
        "spatial_reference_json": json.dumps(metadata.get("extent", {}).get("spatialReference", {}), sort_keys=True),
        "source_feature_count": source_count,
        "retrieved_record_count": len(rows),
        "fields": "|".join(fields),
        "geometry_downloaded": False,
        "candidate_vintage_status": layer_config["vintage_status"],
        "retrieved_utc": datetime.now(timezone.utc).isoformat(),
        "relative_path": path.relative_to(ROOT).as_posix(),
        "size_bytes": path.stat().st_size,
        "sha256": sha256(path),
        "missing_identifiers": sum(
            not any(str(row.get(field, "")).strip() for field in fields if field not in {"OBJECTID", "FID"})
            for row in rows
        ),
        "rights_note": "Public service; no explicit reuse licence was found. Attribute tables remain Git-ignored; verify terms before redistribution.",
    }


def main() -> None:
    import argparse

    parser = argparse.ArgumentParser()
    parser.add_argument("--download", action="store_true", help="retrieve statewide village attributes without geometry")
    args = parser.parse_args()
    if not args.download:
        parser.error("pass --download to acquire the candidate attribute tables")

    session = requests.Session()
    session.headers["User-Agent"] = USER_AGENT
    records = [acquire_layer(session, layer) for layer in LAYERS]
    INVENTORY_PATH.parent.mkdir(parents=True, exist_ok=True)
    with INVENTORY_PATH.open("w", newline="", encoding="utf-8-sig") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(records[0]))
        writer.writeheader()
        writer.writerows(records)
    comparison = {
        "run_utc": datetime.now(timezone.utc).isoformat(),
        "status": "ATTRIBUTE_RECORDS_ACQUIRED_COMPARISON_PENDING",
        "sources": [
            {
                "source_id": row["source_id"],
                "relative_path": row["relative_path"],
                "sha256": row["sha256"],
                "feature_count": row["retrieved_record_count"],
                "geometry_downloaded": False,
            }
            for row in records
        ],
        "provisional_only": True,
        "boundary_certified": False,
    }
    COMPARISON_PATH.write_text(json.dumps(comparison, indent=2), encoding="utf-8")
    print(json.dumps(comparison, indent=2))


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""Inventory TGRAC boundary services and acquire small candidate layers.

All downloaded features remain provisional source material. This script does
not certify a legal metropolitan boundary or assign a legal vintage.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parents[1]
DESTINATION = ROOT / "raw" / "boundaries" / "candidates"
INVENTORY = ROOT / "metadata" / "boundary_candidate_layer_inventory.csv"
USER_AGENT = "Hyderabad-GeoSpatial-Research/1.0 (public candidate-layer inventory)"

SOURCES = (
    {
        "source_id": "TIS_VILLAGE_2011_CANDIDATE",
        "provider": "Telangana State Remote Sensing Applications Centre (TGRAC)",
        "service": "TIS_Folder/Tank_Information_System/MapServer",
        "layer_id": 10,
        "download_geometry": False,
        "role": "Statewide village-boundary reference with 2011 village code field",
        "vintage_status": "2011-code field; geometry vintage and legal suitability unverified",
    },
    {
        "source_id": "LIS_ADMIN_VILLAGE_CANDIDATE",
        "provider": "Telangana State Remote Sensing Applications Centre (TGRAC)",
        "service": "LIS_Folder/LandInformationSystem_Admin/MapServer",
        "layer_id": 2,
        "download_geometry": False,
        "role": "Statewide village-boundary candidate for comparison with TIS",
        "vintage_status": "DMV_1991 field; geometry vintage and legal suitability unverified",
    },
    {
        "source_id": "TIS_QUERY_VILLAGE_CANDIDATE",
        "provider": "Telangana State Remote Sensing Applications Centre (TGRAC)",
        "service": "TIS_Folder/Tank_Information_System_Query/MapServer",
        "layer_id": 2,
        "download_geometry": False,
        "role": "TIS query-layer comparison candidate",
        "vintage_status": "2011-code field; geometry vintage and legal suitability unverified",
    },
    {
        "source_id": "TIS_HMDA_ORR_GHMC_VILLAGES",
        "provider": "Telangana State Remote Sensing Applications Centre (TGRAC)",
        "service": "TIS_Folder/HMDA_ORR_GHMC_Water_Bodies/MapServer",
        "layer_id": 9,
        "download_geometry": True,
        "role": "HMDA/ORR/GHMC village geometry candidate",
        "vintage_status": "administrative membership and legal vintage unverified",
    },
    {
        "source_id": "TIS_HMDA_ORR_GHMC_POLYGONS",
        "provider": "Telangana State Remote Sensing Applications Centre (TGRAC)",
        "service": "TIS_Folder/HMDA_ORR_GHMC_Water_Bodies/MapServer",
        "layer_id": 6,
        "download_geometry": True,
        "role": "HMDA/ORR/GHMC extent polygons candidate",
        "vintage_status": "legal vintage and area method unverified",
    },
    {
        "source_id": "TCUR_CORE_VILLAGES",
        "provider": "Telangana State Remote Sensing Applications Centre (TGRAC)",
        "service": "TCUR_Folder/TCUR_Telangana_Core_Urban_Region_V2/MapServer",
        "layer_id": 21,
        "download_geometry": True,
        "role": "313 village polygons in proposed core urban area candidate",
        "vintage_status": "limited stated coverage; source-vintage and legal suitability unverified",
    },
    {
        "source_id": "TCUR_MANDALS",
        "provider": "Telangana State Remote Sensing Applications Centre (TGRAC)",
        "service": "TCUR_Folder/TCUR_Telangana_Core_Urban_Region_V2/MapServer",
        "layer_id": 20,
        "download_geometry": True,
        "role": "47 mandal polygons candidate",
        "vintage_status": "limited stated coverage; source-vintage and legal suitability unverified",
    },
    {
        "source_id": "TCUR_HMDA_BOUNDARY",
        "provider": "Telangana State Remote Sensing Applications Centre (TGRAC)",
        "service": "TCUR_Folder/TCUR_Telangana_Core_Urban_Region_V2/MapServer",
        "layer_id": 52,
        "download_geometry": True,
        "role": "HMDA Boundary named layer candidate",
        "vintage_status": "legal vintage and area method unverified",
    },
    {
        "source_id": "TCUR_RRR_BOUNDARY",
        "provider": "Telangana State Remote Sensing Applications Centre (TGRAC)",
        "service": "TCUR_Folder/TCUR_Telangana_Core_Urban_Region_V2/MapServer",
        "layer_id": 51,
        "download_geometry": True,
        "role": "Regional Ring Road 8,589 km2 named layer candidate",
        "vintage_status": "planning reference only; legal HMR boundary suitability unverified",
    },
)


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def request_json(session: requests.Session, url: str, params: dict) -> dict:
    response = session.get(url, params=params, timeout=(30, 180))
    response.raise_for_status()
    try:
        payload = response.json()
    except ValueError as error:
        raise ValueError(f"TGRAC returned non-JSON content for {response.url}") from error
    if "error" in payload:
        raise RuntimeError(f"TGRAC error for {response.url}: {payload['error']}")
    return payload


def acquire_layer(session: requests.Session, source: dict) -> dict:
    service_url = f"https://tgrac.telangana.gov.in/arcgis/rest/services/{source['service']}"
    layer_url = f"{service_url}/{source['layer_id']}"
    layer = request_json(session, layer_url, {"f": "json"})
    if "name" not in layer or "geometryType" not in layer:
        raise ValueError(f"layer metadata is incomplete: {layer_url}")
    query_url = f"{layer_url}/query"
    count_payload = request_json(
        session,
        query_url,
        {"where": "1=1", "returnCountOnly": "true", "f": "json"},
    )
    expected_count = int(count_payload.get("count", -1))
    if expected_count < 0:
        raise ValueError(f"feature count missing for {layer_url}")
    fields = [field.get("name", "") for field in layer.get("fields", [])]
    saved_files: list[str] = []
    saved_hashes: list[str] = []
    saved_features = 0

    if source["download_geometry"]:
        ids_payload = request_json(
            session,
            query_url,
            {"where": "1=1", "returnIdsOnly": "true", "f": "json"},
        )
        object_ids = ids_payload.get("objectIds") or []
        if len(object_ids) != expected_count:
            raise ValueError(
                f"object ID count ({len(object_ids)}) differs from advertised feature count "
                f"({expected_count}) for {layer_url}"
            )
        source_dir = DESTINATION / source["source_id"].lower()
        source_dir.mkdir(parents=True, exist_ok=True)
        for offset in range(0, len(object_ids), 100):
            batch = object_ids[offset : offset + 100]
            payload = request_json(
                session,
                query_url,
                {
                    "objectIds": ",".join(str(object_id) for object_id in batch),
                    "outFields": "*",
                    "returnGeometry": "true",
                    "outSR": "4326",
                    "f": "json",
                },
            )
            features = payload.get("features")
            if not isinstance(features, list) or len(features) != len(batch):
                raise ValueError(
                    f"feature batch mismatch for {source['source_id']}: "
                    f"requested {len(batch)}, received {len(features or [])}"
                )
            relative_name = (
                f"{source['source_id'].lower()}_part_{offset // 100 + 1:03d}.json"
            )
            destination = source_dir / relative_name
            temporary = destination.with_suffix(destination.suffix + ".part")
            temporary.write_text(json.dumps(payload, separators=(",", ":")), encoding="utf-8")
            temporary.replace(destination)
            saved_files.append(destination.relative_to(ROOT).as_posix())
            saved_hashes.append(sha256(destination))
            saved_features += len(features)
        if saved_features != expected_count:
            raise ValueError(
                f"saved feature count ({saved_features}) differs from advertised count "
                f"({expected_count}) for {layer_url}"
            )

    return {
        "source_id": source["source_id"],
        "provider": source["provider"],
        "service_url": service_url,
        "layer_url": layer_url,
        "layer_name": layer["name"],
        "geometry_type": layer.get("geometryType", ""),
        "spatial_reference_json": json.dumps(layer.get("extent", {}).get("spatialReference", {}), sort_keys=True),
        "extent_json": json.dumps(layer.get("extent", {}), sort_keys=True),
        "fields": "|".join(fields),
        "advertised_feature_count": expected_count,
        "retrieved_feature_count": saved_features if source["download_geometry"] else "",
        "geometry_downloaded": source["download_geometry"],
        "candidate_role": source["role"],
        "vintage_status": source["vintage_status"],
        "retrieved_utc": datetime.now(timezone.utc).isoformat(),
        "relative_files": "|".join(saved_files),
        "sha256_per_file": "|".join(saved_hashes),
        "rights_note": "Public service; no explicit reuse licence was found. Source data remain Git-ignored; verify terms before redistribution.",
        "boundary_certification_status": "NOT_CERTIFIED_CANDIDATE_ONLY",
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--download",
        action="store_true",
        help="inventory public service metadata and download only the listed small candidate layers",
    )
    args = parser.parse_args()
    if not args.download:
        parser.error("pass --download to query public metadata and acquire candidate geometry")

    session = requests.Session()
    session.headers["User-Agent"] = USER_AGENT
    records = []
    for source in SOURCES:
        print(f"Inspecting {source['source_id']}")
        record = acquire_layer(session, source)
        records.append(record)
        print(
            f"  {record['layer_name']}: {record['advertised_feature_count']} features; "
            f"geometry downloaded={record['geometry_downloaded']}"
        )

    INVENTORY.parent.mkdir(parents=True, exist_ok=True)
    fields = list(records[0]) if records else []
    with INVENTORY.open("w", newline="", encoding="utf-8-sig") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields)
        writer.writeheader()
        writer.writerows(records)
    print(f"Candidate-layer inventory: {INVENTORY}")
    print(f"TGRAC candidate files: {DESTINATION}")
    print("No legal boundary was reconstructed or certified.")


if __name__ == "__main__":
    main()

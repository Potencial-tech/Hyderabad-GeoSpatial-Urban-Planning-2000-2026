#!/usr/bin/env python3
"""Fetch candidate polygon layers from the public TGRAC ArcGIS REST service."""
from pathlib import Path
import requests, json, time

BASE = "https://tgrac.telangana.gov.in/arcgis/rest/services/TCUR_Folder/TCUR_Telangana_Core_Urban_Region_V2/MapServer"
LAYERS = {
    45: "ghmc_boundary",
    48: "ghmc_wards",
    49: "orr_reference_1448_sqkm",
    50: "orr_1km_buffer_reference",
    51: "rrr_reference_8589_sqkm",
    52: "hmda_boundary_candidate_vintage_unconfirmed",
}
OUT = Path("data/raw")
OUT.mkdir(parents=True, exist_ok=True)
session = requests.Session()
session.headers.update({"User-Agent": "HyderabadMetropolitanUrbanResearch/0.1 (research data acquisition)"})

for layer_id, slug in LAYERS.items():
    url = f"{BASE}/{layer_id}/query"
    params = {
        "where": "1=1",
        "outFields": "*",
        "returnGeometry": "true",
        "outSR": "4326",
        "f": "geojson",
    }
    path = OUT / f"tgrac_layer_{layer_id}_{slug}.geojson"
    print(f"Fetching layer {layer_id}: {slug}")
    try:
        response = session.get(url, params=params, timeout=120)
        response.raise_for_status()
        payload = response.json()
        if "error" in payload:
            raise RuntimeError(payload["error"])
        if payload.get("type") != "FeatureCollection":
            raise RuntimeError(f"Unexpected response: {str(payload)[:500]}")
        path.write_text(json.dumps(payload), encoding="utf-8")
        print(f"  Saved {len(payload.get('features', []))} features -> {path}")
    except Exception as exc:
        print(f"  FAILED: {exc}")
        print(f"  Try loading the REST layer in QGIS: {BASE}/{layer_id}")
    time.sleep(1)

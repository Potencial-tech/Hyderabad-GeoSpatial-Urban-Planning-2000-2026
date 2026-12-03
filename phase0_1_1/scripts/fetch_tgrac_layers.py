#!/usr/bin/env python3
"""Download candidate polygon layers from the TGRAC ArcGIS REST service.

Run:
  python -m pip install requests
  python scripts/fetch_tgrac_layers.py

The service may paginate or impose transfer limits. The script requests all features
using returnIdsOnly first, then downloads object IDs in batches.
"""
from pathlib import Path
import requests, json, time, sys

BASE = "https://tgrac.telangana.gov.in/arcgis/rest/services/TCUR_Folder/TCUR_Telangana_Core_Urban_Region_V2/MapServer"
LAYERS = {45:"ghmc_boundary_candidate",48:"wards_municipality_candidate",
          51:"rrr_reference_not_hmr2025",52:"hmda_boundary_candidate_vintage_unknown",
          55:"ward_boundary_candidate"}
OUT = Path("data/raw"); OUT.mkdir(parents=True, exist_ok=True)
S = requests.Session()
S.headers["User-Agent"] = "Hyderabad-Metropolitan-Urban-Research/Phase0.1.1"

for lid, slug in LAYERS.items():
    endpoint = f"{BASE}/{lid}/query"
    try:
        r = S.get(endpoint, params={"where":"1=1","returnIdsOnly":"true","f":"json"}, timeout=90)
        r.raise_for_status()
        j = r.json()
        if "error" in j: raise RuntimeError(j["error"])
        ids = j.get("objectIds") or []
        if not ids:
            print(f"Layer {lid}: no object IDs returned; inspect service manually.")
            continue
        features = []
        for start in range(0, len(ids), 200):
            batch = ids[start:start+200]
            q = {"objectIds":",".join(map(str,batch)), "outFields":"*",
                 "returnGeometry":"true", "outSR":"4326", "f":"geojson"}
            rr = S.get(endpoint, params=q, timeout=120); rr.raise_for_status()
            jj = rr.json()
            if jj.get("type") != "FeatureCollection":
                raise RuntimeError(f"Unexpected batch response: {str(jj)[:400]}")
            features.extend(jj.get("features", []))
            time.sleep(.4)
        payload = {"type":"FeatureCollection","features":features}
        path = OUT / f"tgrac_{lid}_{slug}.geojson"
        path.write_text(json.dumps(payload), encoding="utf-8")
        print(f"Layer {lid}: saved {len(features)} features -> {path}")
    except Exception as e:
        print(f"Layer {lid} FAILED: {e}", file=sys.stderr)
    time.sleep(1)

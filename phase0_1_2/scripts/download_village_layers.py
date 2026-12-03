#!/usr/bin/env python3
"""Download candidate TGRAC revenue-village polygons using ArcGIS REST object-ID batches."""
from pathlib import Path
import requests, json, time, sys

LAYERS = {
    "tis": ("https://tgrac.telangana.gov.in/arcgis/rest/services/TIS_Folder/Tank_Information_System/MapServer/10",
            "tgrac_tis_village_boundary.geojson"),
    "hmda": ("https://tgrac.telangana.gov.in/arcgis/rest/services/HMDA_Folder/HMDA/MapServer/3",
             "tgrac_hmda_village_candidate.geojson"),
    "rrr": ("https://tgrac.telangana.gov.in/arcgis/rest/services/RRR_Folder/RRR/MapServer/79",
            "tgrac_rrr_village_boundary.geojson"),
}
OUT=Path("data/raw"); OUT.mkdir(parents=True,exist_ok=True)
S=requests.Session(); S.headers["User-Agent"]="Hyderabad-Metropolitan-Urban-Research/0.1.2"

for key,(layer,outname) in LAYERS.items():
    try:
        meta=S.get(layer,params={"f":"json"},timeout=60); meta.raise_for_status()
        md=meta.json()
        print(f"\n{key.upper()} layer: {md.get('name')} | CRS: {md.get('extent',{}).get('spatialReference',{})}")
        ids_resp=S.get(layer+"/query",params={"where":"1=1","returnIdsOnly":"true","f":"json"},timeout=120)
        ids_resp.raise_for_status(); ids_json=ids_resp.json()
        if "error" in ids_json: raise RuntimeError(ids_json["error"])
        ids=ids_json.get("objectIds") or []
        print("Object IDs:",len(ids))
        feats=[]
        for start in range(0,len(ids),150):
            batch=ids[start:start+150]
            params={"objectIds":",".join(map(str,batch)),"outFields":"*",
                    "returnGeometry":"true","outSR":"4326","f":"geojson"}
            r=S.get(layer+"/query",params=params,timeout=180); r.raise_for_status()
            j=r.json()
            if j.get("type")!="FeatureCollection":
                raise RuntimeError(f"Non-GeoJSON response: {str(j)[:500]}")
            feats.extend(j.get("features",[]))
            print(f"  fetched {len(feats)}/{len(ids)}")
            time.sleep(.3)
        out=OUT/outname
        out.write_text(json.dumps({"type":"FeatureCollection","features":feats}),encoding="utf-8")
        print("Saved:",out)
    except Exception as e:
        print(f"{key} FAILED: {e}",file=sys.stderr)
    time.sleep(1)

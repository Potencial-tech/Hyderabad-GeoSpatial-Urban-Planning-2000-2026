#!/usr/bin/env python3
"""Download candidate TGRAC village polygon layers using ArcGIS REST object ID batches."""
from pathlib import Path
import requests, json, time, sys

LAYERS = {
    "tis_village_boundary_layer10": "https://tgrac.telangana.gov.in/arcgis/rest/services/TIS_Folder/Tank_Information_System/MapServer/10",
    "tisquery_village_boundary_layer2": "https://tgrac.telangana.gov.in/arcgis/rest/services/TIS_Folder/Tank_Information_System_Query/MapServer/2",
    "lis_village_boundary_layer40": "https://tgrac.telangana.gov.in/arcgis/rest/services/LIS_Folder/LandInformationSystem/MapServer/40",
    "rrr_village_boundary_layer79": "https://tgrac.telangana.gov.in/arcgis/rest/services/RRR_Folder/RRR/MapServer/79",
}
OUT=Path("data/raw"); OUT.mkdir(parents=True,exist_ok=True)
S=requests.Session(); S.headers["User-Agent"]="Hyderabad-Metropolitan-Urban-Research/Phase0.1.3"
for name, layer in LAYERS.items():
    try:
        m=S.get(layer,params={"f":"json"},timeout=90); m.raise_for_status()
        md=m.json()
        print(f"\n{name}: {md.get('name')}; maxRecordCount={md.get('maxRecordCount')}; fields={[f.get('name') for f in md.get('fields',[])]}")
        q=S.get(layer+"/query",params={"where":"1=1","returnIdsOnly":"true","f":"json"},timeout=120); q.raise_for_status()
        jj=q.json()
        if "error" in jj: raise RuntimeError(jj["error"])
        ids=jj.get("objectIds") or []
        print("object IDs:",len(ids))
        feats=[]
        for i in range(0,len(ids),150):
            p={"objectIds":",".join(map(str,ids[i:i+150])),"outFields":"*","returnGeometry":"true","outSR":"4326","f":"geojson"}
            r=S.get(layer+"/query",params=p,timeout=180); r.raise_for_status()
            obj=r.json()
            if obj.get("type")!="FeatureCollection": raise RuntimeError(str(obj)[:500])
            feats.extend(obj.get("features",[]))
            print(f"  downloaded {len(feats)}/{len(ids)}")
            time.sleep(.25)
        path=OUT/f"{name}.geojson"
        path.write_text(json.dumps({"type":"FeatureCollection","features":feats}),encoding="utf-8")
        print("saved",path)
    except Exception as e:
        print("FAILED",name,repr(e),file=sys.stderr)
    time.sleep(1)

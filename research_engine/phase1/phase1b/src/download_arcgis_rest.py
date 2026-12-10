#!/usr/bin/env python3
"""Download ArcGIS REST polygon layers to GeoJSON with paging.
Use only public services listed in config/boundary_sources.csv.
Requires internet access from the machine running this script.
"""
import argparse, json, time
from pathlib import Path
import requests
from shapely.geometry import shape, mapping, Polygon, MultiPolygon, Point

ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/"phase1b/data/raw/boundaries"
SOURCES={
 "tgrac_village_gwp":("https://tgrac.telangana.gov.in/arcgis/rest/services/GWP_Folder/GWP/MapServer/5",1000),
 "tgrac_mandal_gwp":("https://tgrac.telangana.gov.in/arcgis/rest/services/GWP_Folder/GWP/MapServer/4",1000),
 "tgiic_village":("https://tgrac.telangana.gov.in/arcgis/rest/services/TGIIC_Folder/BaseLayers/MapServer/4",1000),
 "tcur_hmda_candidate":("https://tgrac.telangana.gov.in/arcgis/rest/services/TCUR_Folder/TCUR_Telangana_Core_Urban_Region_V2/MapServer/52",1000),
 "tcur_rrr_candidate":("https://tgrac.telangana.gov.in/arcgis/rest/services/TCUR_Folder/TCUR_Telangana_Core_Urban_Region_V2/MapServer/51",1000),
 "tcur_ghmc_candidate":("https://tgrac.telangana.gov.in/arcgis/rest/services/TCUR_Folder/TCUR_Telangana_Core_Urban_Region_V2/MapServer/45",1000),
 "tcur_wards_candidate":("https://tgrac.telangana.gov.in/arcgis/rest/services/TCUR_Folder/TCUR_Telangana_Core_Urban_Region_V2/MapServer/55",1000),
 "ghmc_municipal_candidate":("https://gisserver.neogeoinfo.in/server/rest/services/GHMC/ghmc_hyd/MapServer/4",2000),
 "ghmc_wards_candidate":("https://gisserver.neogeoinfo.in/server/rest/services/GHMC/ghmc_hyd/MapServer/11",2000),
}
S=requests.Session(); S.headers.update({"User-Agent":"Hyderabad-GeoData-Acquisition/1.1"})
def arcgeom(g, geom_type):
    if not g: return None
    if "x" in g and "y" in g: return {"type":"Point","coordinates":[g["x"],g["y"]]}
    if "paths" in g:
        paths=g["paths"]
        return {"type":"LineString","coordinates":paths[0]} if len(paths)==1 else {"type":"MultiLineString","coordinates":paths}
    if "rings" in g:
        # Esri JSON convention: exterior rings clockwise, interior rings counter-clockwise.
        def signed_area(ring):
            return sum(ring[i][0]*ring[i+1][1]-ring[i+1][0]*ring[i][1]
                       for i in range(len(ring)-1))/2.0
        shells=[r for r in g["rings"] if signed_area(r) < 0]
        holes=[r for r in g["rings"] if signed_area(r) >= 0]
        shell_polys=[Polygon(r) for r in shells]
        assigned=[[] for _ in shells]
        for hole in holes:
            probe=Point(hole[0])
            candidates=[i for i,poly in enumerate(shell_polys) if poly.covers(probe)]
            if candidates:
                owner=min(candidates,key=lambda i:shell_polys[i].area)
                assigned[owner].append(hole)
        polys=[Polygon(shells[i],assigned[i]) for i in range(len(shells))]
        polys=[p for p in polys if not p.is_empty]
        if not polys: return None
        merged=polys[0] if len(polys)==1 else MultiPolygon(polys)
        return mapping(merged)
    return None
def download(key):
    url,limit=SOURCES[key]
    meta=S.get(url,params={"f":"pjson"},timeout=90); meta.raise_for_status(); md=meta.json()
    if "error" in md: raise RuntimeError(md["error"])
    count_url=url+"/query"
    oid_field=md.get("objectIdField") or md.get("objectIdFieldName") or "OBJECTID"
    # Query all object IDs first, then fetch in batches for reliable paging.
    q={"where":"1=1","returnIdsOnly":"true","f":"json"}
    rr=S.get(count_url,params=q,timeout=120); rr.raise_for_status(); ids=rr.json().get("objectIds")
    if ids is None:
        raise RuntimeError("Service did not return objectIds: "+rr.text[:500])
    features=[]
    for i in range(0,len(ids),limit):
        batch=ids[i:i+limit]
        q={"objectIds":",".join(map(str,batch)),"outFields":"*","returnGeometry":"true","outSR":"4326","f":"json"}
        res=S.get(count_url,params=q,timeout=180); res.raise_for_status(); payload=res.json()
        if "error" in payload: raise RuntimeError(payload["error"])
        for feat in payload.get("features",[]):
            geom=arcgeom(feat.get("geometry"),md.get("geometryType",""))
            if geom:
                features.append({"type":"Feature","properties":feat.get("attributes",{}),"geometry":geom})
        time.sleep(.15)
    fc={"type":"FeatureCollection","name":key,"features":features}
    OUT.mkdir(parents=True,exist_ok=True)
    path=OUT/(key+".geojson")
    path.write_text(json.dumps(fc,ensure_ascii=False),encoding="utf-8")
    return {"key":key,"source":url,"object_id_count":len(ids),"feature_count":len(features),"path":str(path.relative_to(ROOT))}
def main():
    p=argparse.ArgumentParser(); p.add_argument("--layers",nargs="*",choices=sorted(SOURCES),default=["tgrac_village_gwp","tgrac_mandal_gwp","tgiic_village","tcur_hmda_candidate","tcur_ghmc_candidate","tcur_wards_candidate","ghmc_municipal_candidate","ghmc_wards_candidate"])
    a=p.parse_args(); results=[]
    for k in a.layers:
        try: results.append({"status":"DOWNLOADED",**download(k)})
        except Exception as e: results.append({"key":k,"status":"FAILED","error":str(e)})
    report=ROOT/"phase1b/data/reports/arcgis_download_report.json"; report.parent.mkdir(parents=True,exist_ok=True)
    report.write_text(json.dumps(results,indent=2),encoding="utf-8")
    print(json.dumps(results,indent=2))
if __name__=="__main__": main()

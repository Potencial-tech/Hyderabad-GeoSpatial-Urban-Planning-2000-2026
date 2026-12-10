#!/usr/bin/env python3
"""Hyderabad GeoData Acquisition Engine — Phase 1.
Downloads catalogued direct GeoJSON sources, computes checksums, and validates
file readability, CRS, geometry types, validity, bounds and feature counts.
It does NOT certify legal authority, temporal currency or positional accuracy.
"""
from __future__ import annotations
import argparse, csv, hashlib, json, logging, os, re, sys, time
from pathlib import Path
from urllib.parse import urlparse, unquote
import requests

ROOT = Path(__file__).resolve().parents[1]
CATALOG = ROOT / "config" / "dataset_catalog.csv"
RAW = ROOT / "data" / "raw"
REPORTS = ROOT / "data" / "reports"
LOGS = ROOT / "logs"
UA = "Hyderabad-GeoData-Acquisition-Engine/1.0 (research; contact: project maintainer)"
SESSION = requests.Session()
SESSION.headers.update({"User-Agent": UA})

def safe_name(s):
    return re.sub(r"[^A-Za-z0-9._-]+", "_", s).strip("_")[:100]

def sha256(path):
    h=hashlib.sha256()
    with open(path,"rb") as f:
        for block in iter(lambda:f.read(1024*1024),b""): h.update(block)
    return h.hexdigest()

def load_catalog():
    with CATALOG.open(encoding="utf-8-sig",newline="") as f:
        return list(csv.DictReader(f))

def download(row, force=False, timeout=120):
    url=row["source_url"]
    if row["download_method"] != "direct_https" or row["format"] != "GeoJSON":
        return {"dataset_id":row["dataset_id"],"status":"NOT_DIRECT_DOWNLOAD","detail":"Use source-specific workflow documented in docs/ACQUISITION_GUIDE.md"}
    folder=RAW/"lakeer"
    folder.mkdir(parents=True,exist_ok=True)
    path=folder/(safe_name(row["dataset_id"]+"_"+row["dataset_name"])+".geojson")
    if path.exists() and not force:
        return {"dataset_id":row["dataset_id"],"status":"ALREADY_PRESENT","path":str(path.relative_to(ROOT)),"bytes":path.stat().st_size,"sha256":sha256(path)}
    tmp=path.with_suffix(path.suffix+".part")
    try:
        with SESSION.get(url,stream=True,timeout=timeout) as r:
            r.raise_for_status()
            ctype=r.headers.get("Content-Type","")
            total=0
            with tmp.open("wb") as out:
                for chunk in r.iter_content(1024*1024):
                    if chunk:
                        total+=len(chunk)
                        if total > 100*1024*1024:
                            raise RuntimeError("Safety cap exceeded (100 MB); inspect source before downloading.")
                        out.write(chunk)
        # Validate JSON syntax before promotion.
        with tmp.open(encoding="utf-8") as f: json.load(f)
        os.replace(tmp,path)
        return {"dataset_id":row["dataset_id"],"status":"DOWNLOADED","path":str(path.relative_to(ROOT)),"bytes":path.stat().st_size,"sha256":sha256(path),"content_type":ctype}
    except Exception as e:
        if tmp.exists(): tmp.unlink()
        return {"dataset_id":row["dataset_id"],"status":"DOWNLOAD_FAILED","error":str(e)}

def validate_geojson(path, dataset_id):
    result={"dataset_id":dataset_id,"path":str(path.relative_to(ROOT))}
    try:
        import geopandas as gpd
        gdf=gpd.read_file(path)
        result.update({
          "status":"READABLE",
          "feature_count":int(len(gdf)),
          "crs":str(gdf.crs) if gdf.crs else None,
          "geometry_types":sorted(str(x) for x in gdf.geom_type.dropna().unique()),
          "null_geometry_count":int(gdf.geometry.isna().sum()),
          "empty_geometry_count":int(gdf.geometry.is_empty.sum()),
          "invalid_geometry_count":int((~gdf.geometry.is_valid).sum()),
          "bounds": [float(x) for x in gdf.total_bounds] if len(gdf) else None,
          "columns":list(gdf.columns)
        })
        if not gdf.crs:
            result["qa_warning"]="CRS missing; do not assign EPSG:4326 without source confirmation. RFC 7946 GeoJSON normally uses WGS84 longitude/latitude."
        if result["invalid_geometry_count"] or result["null_geometry_count"] or result["empty_geometry_count"]:
            result["status"]="READABLE_WITH_GEOMETRY_WARNINGS"
    except Exception as e:
        result.update({"status":"VALIDATION_FAILED","error":str(e)})
    return result

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--download",action="store_true",help="Download all direct GeoJSON rows")
    p.add_argument("--validate",action="store_true",help="Validate all local GeoJSON files")
    p.add_argument("--force",action="store_true",help="Redownload existing files")
    p.add_argument("--ids",nargs="*",help="Optional dataset IDs")
    args=p.parse_args()
    REPORTS.mkdir(parents=True,exist_ok=True); LOGS.mkdir(parents=True,exist_ok=True)
    logging.basicConfig(filename=LOGS/"phase1.log",level=logging.INFO,format="%(asctime)s %(levelname)s %(message)s")
    rows=load_catalog()
    if args.ids: rows=[r for r in rows if r["dataset_id"] in args.ids]
    outputs=[]
    if args.download:
        for row in rows:
            item=download(row,args.force); outputs.append(item); logging.info(json.dumps(item))
    if args.validate:
        for f in sorted(RAW.rglob("*.geojson")):
            dsid=f.name.split("_")[0]
            outputs.append(validate_geojson(f,dsid))
    if not args.download and not args.validate:
        p.print_help(); return 2
    out=REPORTS/"phase1_run_report.json"
    out.write_text(json.dumps({"run_date":time.strftime("%Y-%m-%dT%H:%M:%SZ",time.gmtime()),"results":outputs},indent=2),encoding="utf-8")
    print(json.dumps({"report":str(out.relative_to(ROOT)),"result_count":len(outputs),"statuses":{s:sum(1 for x in outputs if x.get("status")==s) for s in sorted({x.get("status","UNKNOWN") for x in outputs})}},indent=2))
    return 0
if __name__=="__main__": sys.exit(main())

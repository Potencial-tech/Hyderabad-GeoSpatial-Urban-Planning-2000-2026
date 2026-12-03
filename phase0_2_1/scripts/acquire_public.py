import argparse, json, os, csv, time
from pathlib import Path
from datetime import datetime, timezone
import requests
from pystac_client import Client
import planetary_computer

ROOT = Path(__file__).resolve().parents[1]
STAC = "https://planetarycomputer.microsoft.com/api/stac/v1"
DEFAULT_BBOX = [76.8, 16.3, 78.8, 18.3]  # provisional search envelope only
COLLECTIONS = {
    "landsat-c2-l2": ("landsat-c2-l2", "landsat"),
    "sentinel-2-l2a": ("sentinel-2-l2a", "sentinel2"),
}

def read_aoi(path):
    import geopandas as gpd
    gdf = gpd.read_file(path).to_crs(4326)
    return gdf.total_bounds.tolist()

def log_event(row):
    p = ROOT / "logs/acquisition_log.csv"
    p.parent.mkdir(parents=True, exist_ok=True)
    exists = p.exists()
    with p.open("a", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["timestamp_utc","source","item_id","action","status","details"])
        if not exists: w.writeheader()
        w.writerow(row)

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--aoi")
    ap.add_argument("--collections", nargs="+", default=["landsat-c2-l2","sentinel-2-l2a"])
    ap.add_argument("--start", default="2000-01-01")
    ap.add_argument("--end", default="2026-12-03")
    ap.add_argument("--max-items", type=int, default=300)
    ap.add_argument("--download-assets", nargs="*", default=[])
    args = ap.parse_args()
    bbox = read_aoi(args.aoi) if args.aoi else DEFAULT_BBOX
    if not args.aoi:
        print("WARNING: provisional bounding box only; not a certified HMR polygon.")
    client = Client.open(STAC)
    out = ROOT / "metadata/stac_items.jsonl"
    out.parent.mkdir(parents=True, exist_ok=True)
    count = 0
    with out.open("w", encoding="utf-8") as f:
        for name in args.collections:
            if name not in COLLECTIONS:
                print(f"Skipping unknown collection: {name}"); continue
            collection, folder = COLLECTIONS[name]
            search = client.search(collections=[collection], bbox=bbox,
                                   datetime=f"{args.start}T00:00:00Z/{args.end}T23:59:59Z",
                                   max_items=args.max_items)
            items = list(search.items())
            print(f"{collection}: {len(items)} candidate items")
            for item in items:
                props = item.properties
                record = {"collection":collection,"id":item.id,"datetime":props.get("datetime"),
                          "cloud_cover":props.get("eo:cloud_cover"),"bbox":item.bbox,
                          "platform":props.get("platform"),"instruments":props.get("instruments"),
                          "assets":{k:v.href for k,v in item.assets.items()}}
                f.write(json.dumps(record)+"\n"); count += 1
                log_event({"timestamp_utc":datetime.now(timezone.utc).isoformat(),"source":collection,
                           "item_id":item.id,"action":"STAC_SEARCH","status":"METADATA_FOUND","details":str(props.get('datetime'))})
                if args.download_assets:
                    signed = planetary_computer.sign(item)
                    dest = ROOT / "raw" / folder / item.id
                    dest.mkdir(parents=True, exist_ok=True)
                    for asset_key in args.download_assets:
                        if asset_key not in signed.assets: continue
                        href = signed.assets[asset_key].href
                        target = dest / f"{asset_key}_{Path(href.split('?')[0]).name}"
                        if target.exists(): continue
                        try:
                            with requests.get(href, stream=True, timeout=120) as r:
                                r.raise_for_status()
                                with target.open("wb") as fp:
                                    for chunk in r.iter_content(1024*1024):
                                        if chunk: fp.write(chunk)
                            log_event({"timestamp_utc":datetime.now(timezone.utc).isoformat(),"source":collection,
                                       "item_id":item.id,"action":f"DOWNLOAD_{asset_key}","status":"DOWNLOADED","details":str(target.relative_to(ROOT))})
                        except Exception as e:
                            log_event({"timestamp_utc":datetime.now(timezone.utc).isoformat(),"source":collection,
                                       "item_id":item.id,"action":f"DOWNLOAD_{asset_key}","status":"FAILED","details":repr(e)})
                            print("Download failed", item.id, asset_key, e)
    print(f"Wrote {count} records to {out}")

if __name__ == "__main__": main()

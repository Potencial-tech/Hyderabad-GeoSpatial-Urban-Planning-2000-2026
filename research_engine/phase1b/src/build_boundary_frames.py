#!/usr/bin/env python3
"""Build legal-schedule-selected boundary frames from official village polygons.
Requires complete, manually transcribed legal schedules. Fails closed on unmatched rows.
"""
import argparse, csv, re, json
from pathlib import Path
import geopandas as gpd
from shapely.ops import unary_union
ROOT=Path(__file__).resolve().parents[2]
def norm(x):
    return re.sub(r"[^a-z0-9]+","",str(x or "").lower())
def pick_col(cols,candidates):
    lookup={norm(c):c for c in cols}
    for c in candidates:
        if norm(c) in lookup:return lookup[norm(c)]
    raise ValueError(f"Could not find any of {candidates}; columns={list(cols)}")
def build(schedule_path, source_path, out_path, label):
    sched=list(csv.DictReader(open(schedule_path,encoding="utf-8-sig")))
    if not sched or any(not x.get("village") or not x.get("mandal") or not x.get("district") for x in sched):
        raise ValueError(f"{schedule_path} is empty or contains blank schedule rows")
    if any(x.get("schedule_status")=="TEMPLATE_ONLY" for x in sched):
        raise ValueError("Schedule still contains TEMPLATE_ONLY row; populate the complete Gazette schedule.")
    gdf=gpd.read_file(source_path)
    c_v=pick_col(gdf.columns,["V_Name","Village","Village_Name","Village_T","VILLAGE","Village Name"])
    c_m=pick_col(gdf.columns,["Subdistt","Mandal","Mandal_Name","Mandal_T","Mandal Name"])
    c_d=pick_col(gdf.columns,["District","Dist_Name","District_Name","District_T"])
    gdf["_key"]=gdf[c_d].map(norm)+"|"+gdf[c_m].map(norm)+"|"+gdf[c_v].map(norm)
    # Do not silently collapse spelling variants; aliases must be explicitly mapped in schedule.
    if gdf["_key"].duplicated().any():
        dup=gdf.loc[gdf["_key"].duplicated(keep=False),["_key"]].drop_duplicates()
        raise ValueError(f"Duplicate district/mandal/village keys in source layer ({len(dup)}); resolve with village codes before building.")
    bykey={k:i for i,k in enumerate(gdf["_key"])}
    matches=[]; missing=[]
    for row in sched:
        k=norm(row["district"])+"|"+norm(row["mandal"])+"|"+norm(row["village"])
        idx=bykey.get(k)
        if idx is None: missing.append(row)
        else: matches.append(idx)
    if missing:
        p=Path(out_path).with_suffix(".unmatched.csv")
        with p.open("w",newline="",encoding="utf-8") as f:
            w=csv.DictWriter(f,fieldnames=list(missing[0].keys())); w.writeheader(); w.writerows(missing)
        raise ValueError(f"{len(missing)} legal schedule rows unmatched. See {p}")
    selected=gdf.iloc[matches].copy()
    geom=unary_union(selected.geometry)
    out=gpd.GeoDataFrame([{"frame":label,"schedule_rows":len(sched),"matched_rows":len(matches),"source_features":len(selected)}],geometry=[geom],crs=gdf.crs)
    out.to_file(out_path,driver="GeoJSON")
    # Write match audit with all matched attributes.
    selected.drop(columns=["_key"]).to_file(str(Path(out_path).with_name(Path(out_path).stem+"_matched_villages.gpkg")),driver="GPKG")
    return {"frame":label,"schedule_rows":len(sched),"matched_rows":len(matches),"unmatched":0,"source_crs":str(gdf.crs),"output":str(out_path)}
def main():
    p=argparse.ArgumentParser(); p.add_argument("--frame",choices=["hmda2008","hmr2025"],required=True)
    p.add_argument("--schedule"); p.add_argument("--villages",default=str(ROOT/"phase1b/data/raw/boundaries/tgrac_village_gwp.geojson"))
    a=p.parse_args()
    if not a.schedule: raise SystemExit("--schedule is required; do not infer the legal village list.")
    out=ROOT/"phase1b/data/processed/boundaries"/(a.frame+"_schedule_union.geojson")
    print(json.dumps(build(a.schedule,a.villages,out,a.frame),indent=2))
if __name__=="__main__": main()

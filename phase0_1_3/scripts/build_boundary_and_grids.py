#!/usr/bin/env python3
"""Build a dissolved boundary and stable clipped analytical grids from reviewed matched IDs."""
import argparse, json
from pathlib import Path
import geopandas as gpd
import pandas as pd
from shapely.geometry import box
from pyproj import Geod

def stable_grid(boundary, size, name):
    minx,miny,maxx,maxy=boundary.total_bounds
    # Fixed global origin (UTM coordinates aligned to multiples of size)
    x0=int(minx//size)*size; y0=int(miny//size)*size
    rows=[]; ids=[]
    ix=0
    x=x0
    while x<maxx:
        y=y0
        while y<maxy:
            rows.append(box(x,y,x+size,y+size))
            ids.append(f"{name}_{size}_{int(x)}_{int(y)}")
            y+=size
        x+=size
    grid=gpd.GeoDataFrame({"grid_id":ids,"cell_size_m":size},geometry=rows,crs=boundary.crs)
    grid=gpd.overlay(grid,boundary[["geometry"]],how="intersection",keep_geom_type=True)
    grid["clipped_area_km2"]=grid.geometry.area/1e6
    grid["full_cell_area_km2"]=(size*size)/1e6
    grid["boundary_id"]=name
    return grid

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--geometry",required=True); p.add_argument("--schedule",required=True)
    p.add_argument("--name",required=True); p.add_argument("--expected-area-km2",type=float,required=True)
    p.add_argument("--code-field",default="vlgcd11"); p.add_argument("--schedule-code-field",default="matched_village_code")
    p.add_argument("--outdir",default="data/validated")
    a=p.parse_args()
    out=Path(a.outdir); out.mkdir(parents=True,exist_ok=True)
    g=gpd.read_file(a.geometry); s=pd.read_csv(a.schedule,dtype=str).fillna("")
    if a.code_field not in g: raise SystemExit(f"Geometry missing {a.code_field}")
    if a.schedule_code_field not in s: raise SystemExit(f"Schedule missing {a.schedule_code_field}")
    codes=set(s[a.schedule_code_field].astype(str)); codes.discard("")
    if len(codes)!=len(s): raise SystemExit("Schedule has blank or duplicate matched codes; resolve before dissolve.")
    selected=g[g[a.code_field].astype(str).isin(codes)].copy()
    missing=codes-set(selected[a.code_field].astype(str))
    if missing: raise SystemExit(f"{len(missing)} gazette village codes not found in geometry.")
    if len(selected)!=len(codes): raise SystemExit("Selected geometry feature count differs from unique gazette code count; inspect duplicates.")
    if selected.geometry.isna().any() or selected.geometry.is_empty.any(): raise SystemExit("Null/empty geometry found.")
    selected=selected.to_crs("EPSG:32644")
    invalid=int((~selected.geometry.is_valid).sum())
    selected["geometry"]=selected.geometry.make_valid()
    boundary=selected.dissolve()
    boundary["boundary_id"]=a.name
    area_planar=float(boundary.geometry.area.sum()/1e6)
    geod=Geod(ellps="WGS84")
    geom_wgs=boundary.to_crs("EPSG:4326").geometry.iloc[0]
    area_geod=abs(geod.geometry_area_perimeter(geom_wgs)[0])/1e6
    delta=area_planar-a.expected_area_km2
    report={"boundary_id":a.name,"source_features":len(g),"gazette_rows":len(s),"unique_matched_codes":len(codes),
            "selected_features":len(selected),"invalid_before_make_valid":invalid,
            "planar_area_km2_epsg32644":area_planar,"geodesic_area_km2_wgs84":area_geod,
            "government_stated_area_km2":a.expected_area_km2,"planar_delta_km2":delta,
            "planar_delta_percent":delta/a.expected_area_km2*100,
            "warning":"Area comparison is a reconciliation check; do not force-fit geometry."}
    boundary_path=out/f"{a.name}.gpkg"
    boundary.to_file(boundary_path,layer=a.name,driver="GPKG")
    (out/f"{a.name}_validation.json").write_text(json.dumps(report,indent=2),encoding="utf-8")
    print(json.dumps(report,indent=2))
    for size in [500,1000]:
        grid=stable_grid(boundary,size,a.name)
        grid.to_file(out/f"{a.name}_grid_{size}m.gpkg",layer=f"grid_{size}m",driver="GPKG")
        print(f"Created {len(grid)} cells at {size} m.")
if __name__=="__main__": main()

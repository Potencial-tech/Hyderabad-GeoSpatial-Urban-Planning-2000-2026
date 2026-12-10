#!/usr/bin/env python3
"""Compare GHSL built-surface sums with thresholded 100m cell-area definitions."""
import argparse,csv
from pathlib import Path
import geopandas as gpd
import numpy as np
import pandas as pd
import rasterio
from pyproj import CRS
from rasterio.mask import mask

THRESHOLDS=[0,0.25,0.50,0.75]
def main():
    p=argparse.ArgumentParser();p.add_argument('--manifest',required=True);p.add_argument('--zones',required=True);p.add_argument('--out',required=True);a=p.parse_args()
    rows=list(csv.DictReader(open(a.manifest,newline='',encoding='utf-8-sig')));zones=gpd.read_file(a.zones)
    if zones.empty or zones.crs is None or 'boundary_status' not in zones or not zones.boundary_status.astype(str).str.lower().eq('approved_for_research').all(): raise SystemExit('FAIL-CLOSED: zones not approved')
    if zones.geometry.isna().any() or zones.geometry.is_empty.any() or (~zones.geometry.is_valid).any(): raise SystemExit('FAIL-CLOSED: invalid zone geometry')
    out=Path(a.out);out.mkdir(parents=True,exist_ok=True);records=[]
    for r in rows:
        if r.get('product')!='GHSL-BUILT-S' or r.get('status','').lower() not in ('ready','approved_for_analysis'):continue
        fp=Path(r['filename']);fp=fp if fp.is_absolute() else Path(a.manifest).resolve().parents[1]/fp
        with rasterio.open(fp) as ds:
            if ds.crs is None or not ds.crs.is_projected:raise SystemExit(f'FAIL-CLOSED: projected raster required {fp}')
            factor=CRS.from_user_input(ds.crs).axis_info[0].unit_conversion_factor if CRS.from_user_input(ds.crs).axis_info else 1.0
            cell_area_m2=abs(ds.transform.a*ds.transform.e-ds.transform.b*ds.transform.d)*(factor**2)
            if not 9000<=cell_area_m2<=11000:raise SystemExit(f'Expected ~10,000 m2 GHSL cells; got {cell_area_m2} in {fp}')
            for z in zones.itertuples():
                geom=gpd.GeoSeries([z.geometry],crs=zones.crs).to_crs(ds.crs).iloc[0]
                a1,tr=mask(ds,[geom.__geo_interface__],indexes=1,crop=True,filled=False,all_touched=False)
                ma=np.ma.asarray(a1); vals=ma.compressed().astype('float64'); valid=vals[np.isfinite(vals)]
                total_surface=float(valid.sum()) if valid.size else 0.0
                for frac in THRESHOLDS:
                    threshold=frac*cell_area_m2
                    n=int((valid>=threshold).sum()) if frac>0 else int((valid>0).sum())
                    records.append({'layer_id':r['layer_id'],'epoch':r['epoch'],'temporal_status':r['temporal_status'],'zone_id':z.zone_id,'boundary_release_id':getattr(z,'boundary_release_id',''),'built_surface_sum_km2':total_surface/1e6,'cell_built_fraction_threshold':frac,'thresholded_cell_area_km2':n*cell_area_m2/1e6,'thresholded_cell_count':n,'valid_cell_count':int(valid.size),'cell_area_m2':cell_area_m2,'qa_status':'pass'})
    if not records:raise SystemExit('No ready GHSL built-up rasters; sensitivity output not created.')
    pd.DataFrame(records).to_csv(out/'builtup_threshold_sensitivity.csv',index=False)
    print(f'Wrote {len(records)} built-up sensitivity records')
if __name__=='__main__':main()

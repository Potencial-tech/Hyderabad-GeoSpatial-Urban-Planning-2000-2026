#!/usr/bin/env python3
"""Compute confidence-thresholded Dynamic World class shares by approved zone."""
import argparse, csv
from pathlib import Path
import geopandas as gpd
import numpy as np
import pandas as pd
import rasterio
from rasterio.mask import mask
from rasterio.features import geometry_mask

CLASSES=['water','trees','grass','flooded_vegetation','crops','shrub_and_scrub','built','bare','snow_and_ice']
THRESHOLDS=[50,60,70]

def main():
    p=argparse.ArgumentParser(); p.add_argument('--manifest',required=True); p.add_argument('--zones',required=True); p.add_argument('--out',required=True)
    a=p.parse_args(); rows=list(csv.DictReader(open(a.manifest,newline='',encoding='utf-8-sig')))
    zones=gpd.read_file(a.zones)
    if zones.empty or zones.crs is None: raise SystemExit('FAIL-CLOSED: empty zones or missing CRS')
    if 'boundary_status' not in zones or not zones.boundary_status.astype(str).str.lower().eq('approved_for_research').all(): raise SystemExit('FAIL-CLOSED: unapproved boundary')
    if 'boundary_release_id' not in zones or zones.boundary_release_id.isna().any() or zones.boundary_release_id.nunique()!=1: raise SystemExit('FAIL-CLOSED: missing/inconsistent boundary release ID')
    if 'zone_id' not in zones or zones.zone_id.isna().any() or zones.zone_id.duplicated().any(): raise SystemExit('FAIL-CLOSED: zone_id must be unique and non-null')
    if zones.geometry.isna().any() or zones.geometry.is_empty.any() or (~zones.geometry.is_valid).any(): raise SystemExit('FAIL-CLOSED: invalid zone geometries')
    out=Path(a.out); out.mkdir(parents=True,exist_ok=True); results=[]
    for r in rows:
        if r.get('product')!='DYNAMIC-WORLD' or r.get('status','').lower() not in ('ready','approved_for_analysis'): continue
        fp=Path(r['filename']); fp=fp if fp.is_absolute() else Path(a.manifest).resolve().parents[1]/fp
        with rasterio.open(fp) as ds:
            if ds.crs is None or not ds.crs.is_projected: raise SystemExit(f'FAIL-CLOSED: expected projected raster {fp}')
            desc=list(ds.descriptions); name_to_idx={n:i+1 for i,n in enumerate(desc) if n}
            required=set(CLASSES+['top_probability'])
            if not required.issubset(name_to_idx): raise SystemExit(f'Missing expected band descriptions in {fp}: {sorted(required-set(name_to_idx))}')
            for t in THRESHOLDS:
                label_name=f'label_conf_{t}'
                if label_name not in name_to_idx: raise SystemExit(f'Missing {label_name} in {fp}')
            for zone in zones.itertuples():
                geom=gpd.GeoSeries([zone.geometry],crs=zones.crs).to_crs(ds.crs).iloc[0]
                # The unmasked inside-polygon count is the coverage denominator.
                probe, transform=mask(ds,[geom.__geo_interface__],indexes=name_to_idx['top_probability'],crop=True,filled=False,all_touched=False)
                arr=np.ma.asarray(probe)
                inside=geometry_mask([geom.__geo_interface__],out_shape=arr.shape,transform=transform,invert=True)
                total=int(inside.sum())
                for t in THRESHOLDS:
                    lab,_=mask(ds,[geom.__geo_interface__],indexes=name_to_idx[f'label_conf_{t}'],crop=True,filled=False,all_touched=False)
                    lab=np.ma.asarray(lab)
                    valid=inside & ~np.ma.getmaskarray(lab)
                    vals=np.asarray(lab.data)[valid].astype('int16')
                    nconf=int(vals.size); coverage=100*nconf/total if total else 0.0
                    for code,cls in enumerate(CLASSES):
                        count=int((vals==code).sum())
                        results.append({'layer_id':r['layer_id'],'epoch':r['epoch'],'temporal_status':r['temporal_status'],'zone_id':zone.zone_id,'boundary_release_id':zone.boundary_release_id,'confidence_threshold':t/100,'class_code':code,'class_name':cls,'class_pixel_count':count,'confident_pixel_count':nconf,'zone_pixel_count':total,'class_share_of_confident_pixels_pct':100*count/nconf if nconf else None,'confidence_coverage_pct':coverage,'qa_status':'pass' if nconf else 'no_confident_pixels'})
    if not results: raise SystemExit('No ready Dynamic World rasters were processed; no empirical class-share output created.')
    df=pd.DataFrame(results); df.to_csv(out/'landcover_class_share.csv',index=False)
    sens=df.pivot_table(index=['layer_id','epoch','zone_id','class_name'],columns='confidence_threshold',values='class_share_of_confident_pixels_pct').reset_index()
    if 0.5 in sens and 0.7 in sens: sens['share_delta_70_minus_50_pp']=sens[0.7]-sens[0.5]
    sens.to_csv(out/'landcover_confidence_sensitivity.csv',index=False)
    print(f'Processed {len(df)} class-zone-threshold records')
if __name__=='__main__': main()

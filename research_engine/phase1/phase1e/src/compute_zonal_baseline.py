#!/usr/bin/env python3
"""Compute descriptive raster summaries by approved zones; never imputes nodata."""
import argparse, csv, json
from pathlib import Path
import numpy as np
import pandas as pd
import geopandas as gpd
import rasterio
from pyproj import CRS
from rasterio.mask import mask


def main():
    p=argparse.ArgumentParser()
    p.add_argument('--manifest',required=True); p.add_argument('--zones',required=True); p.add_argument('--out',required=True)
    p.add_argument('--min-coverage',type=float,default=90.0)
    a=p.parse_args()
    rows=list(csv.DictReader(open(a.manifest,newline='',encoding='utf-8-sig')))
    zones=gpd.read_file(a.zones)
    if 'boundary_status' not in zones or not zones.boundary_status.astype(str).str.lower().eq('approved_for_research').all():
        raise SystemExit('FAIL-CLOSED: zone layer is not fully approved_for_research')
    if 'zone_id' not in zones or zones.zone_id.isna().any() or zones.zone_id.duplicated().any(): raise SystemExit('zone_id must be unique and non-null')
    if zones.crs is None or zones.geometry.isna().any() or zones.geometry.is_empty.any() or (~zones.geometry.is_valid).any(): raise SystemExit('Invalid zone geometry/CRS')
    out=Path(a.out); out.mkdir(parents=True,exist_ok=True)
    area_crs=zones.estimate_utm_crs()
    if area_crs is None: raise SystemExit('Cannot estimate metric CRS for zones')
    zmetric=zones.to_crs(area_crs); zmetric['zone_area_km2']=zmetric.geometry.area/1e6
    results=[]
    for r in rows:
        if r.get('status','').lower() not in ('ready','approved_for_analysis'): continue
        if r.get('product') not in ('GHSL-BUILT-S','GHSL-POP'):
            continue  # Dynamic World and Landsat require their dedicated multi-band workflows.
        fp=Path(r['filename'])
        if not fp.is_absolute(): fp=Path(a.manifest).resolve().parents[1]/fp
        with rasterio.open(fp) as ds:
            if ds.crs is None: raise SystemExit(f'Raster missing CRS: {fp}')
            z=zmetric.to_crs(ds.crs)
            if not ds.crs.is_projected:
                raise SystemExit(f'FAIL-CLOSED: projected metric raster CRS required for coverage QA: {fp}')
            axis=CRS.from_user_input(ds.crs).axis_info[0] if CRS.from_user_input(ds.crs).axis_info else None
            unit_factor=axis.unit_conversion_factor if axis else 1.0
            if not axis or 'metre' not in axis.unit_name.lower() and 'meter' not in axis.unit_name.lower():
                raise SystemExit(f'FAIL-CLOSED: raster CRS must use metre units: {ds.crs}')
            band=int(r.get('band') or 1)
            if band<1 or band>ds.count: raise SystemExit(f'Invalid band for {fp}')
            arr=ds.read(band,masked=True)
            nodata=ds.nodata
            pixel_area_m2=abs(ds.transform.a*ds.transform.e-ds.transform.b*ds.transform.d)*(unit_factor**2)
            stats=[]
            for geom in z.geometry:
                try:
                    clipped, _ = mask(ds, [geom.__geo_interface__], indexes=band, crop=True, filled=False, all_touched=False)
                    values=np.ma.array(clipped, copy=False)
                    valid=values.compressed()
                    stats.append({'count':int(valid.size),'sum':float(valid.sum()) if valid.size else None,'mean':float(valid.mean()) if valid.size else None})
                except ValueError:
                    stats.append({'count':0,'sum':None,'mean':None})
            for zone,st in zip(z.itertuples(),stats):
                count=st.get('count') or 0; val_sum=st.get('sum')
                coverage=(count*pixel_area_m2)/(zone.zone_area_km2*1e6)*100 if zone.zone_area_km2 else 0
                rec={'layer_id':r['layer_id'],'product':r['product'],'product_version':r['product_version'],'epoch':r['epoch'],'temporal_status':r['temporal_status'],'variable':r['variable'],'zone_id':zone.zone_id,'boundary_frame':r['boundary_frame'],'boundary_release_id':r['boundary_release_id'],'zone_area_km2':zone.zone_area_km2,'valid_pixel_count':count,'valid_pixel_coverage_pct':coverage,'pixel_area_m2':pixel_area_m2,'raster_sum':val_sum,'raster_mean':st.get('mean'),'qa_status':'pass' if coverage>=a.min_coverage else 'low_coverage'}
                if r['variable']=='built_surface_m2' and val_sum is not None:
                    rec['built_up_km2']=val_sum/1e6
                    rec['built_up_fraction_pct']=100*val_sum/(zone.zone_area_km2*1e6) if zone.zone_area_km2 else None
                    if rec['built_up_fraction_pct'] is not None and rec['built_up_fraction_pct']>100: rec['qa_status']='investigate_fraction_over_100'
                elif r['variable']=='population_count' and val_sum is not None:
                    rec['population_estimate']=val_sum
                    rec['population_density_per_km2']=val_sum/zone.zone_area_km2 if zone.zone_area_km2 else None
                elif r['variable']=='landcover_class':
                    rec['note']='For categorical labels, create one manifest row per class code or use the dedicated class-share workflow; numeric sum is not a meaningful class metric.'
                results.append(rec)
    df=pd.DataFrame(results)
    if df.empty: raise SystemExit('No ready raster rows were processed; no empirical output created.')
    df.to_csv(out/'zonal_baseline_long.csv',index=False)
    # Change rates only for positive baseline and matching layer/product/frame/zone series.
    changes=[]
    for (zone,frame,product,version,release,var),g in df.groupby(['zone_id','boundary_frame','product','product_version','boundary_release_id','variable']):
        g=g.sort_values('epoch')
        for i in range(1,len(g)):
            x,y=g.iloc[i-1],g.iloc[i]
            if var!='built_surface_m2' or pd.isna(x.get('built_up_km2')) or pd.isna(y.get('built_up_km2')): continue
            if x.get('temporal_status')!='modelled_historical_estimate' or y.get('temporal_status')!='modelled_historical_estimate': continue
            if x.get('qa_status')!='pass' or y.get('qa_status')!='pass': continue
            years=int(y.epoch)-int(x.epoch); base=x.built_up_km2; later=y.built_up_km2
            cagr=((later/base)**(1/years)-1)*100 if years>0 and base>0 and later>=0 else np.nan
            changes.append({'zone_id':zone,'boundary_frame':frame,'product':product,'product_version':version,'boundary_release_id':release,'from_epoch':x.epoch,'to_epoch':y.epoch,'built_up_change_km2':later-base,'built_up_cagr_pct_year':cagr,'from_release':x.boundary_release_id,'to_release':y.boundary_release_id})
    if changes: pd.DataFrame(changes).to_csv(out/'builtup_change_metrics.csv',index=False)
    print(json.dumps({'status':'completed','rows':len(df),'output':str(out),'change_pairs':len(changes)},indent=2))
if __name__=='__main__': main()

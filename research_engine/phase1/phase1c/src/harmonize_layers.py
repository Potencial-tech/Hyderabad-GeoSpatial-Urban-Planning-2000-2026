from pathlib import Path
import argparse, csv, hashlib, json, sys
from datetime import datetime, timezone
import geopandas as gpd
from shapely import make_valid

ROOT=Path(__file__).resolve().parents[2]
ANALYSIS_CRS='EPSG:32644'; EXCHANGE_CRS='EPSG:4326'
def stable_uid(layer_id, source_id, key):
    return hashlib.sha256(f'{source_id}|{layer_id}|{key}'.encode()).hexdigest()[:24]
def run(manifest, outdir, repair_invalid=False):
    outdir.mkdir(parents=True,exist_ok=True); reports=[]
    with open(manifest,newline='',encoding='utf-8-sig') as f: rows=list(csv.DictReader(f))
    for row in rows:
        lid=row['layer_id']; raw=row['input_path'].strip()
        if not raw:
            reports.append({'layer_id':lid,'status':'PENDING_INPUT','features':0,'message':'No local input_path; no data fabricated.'}); continue
        src=(Path(manifest).resolve().parent/raw).resolve()
        if not src.exists():
            reports.append({'layer_id':lid,'status':'MISSING_INPUT','path':str(src),'features':0}); continue
        gdf=gpd.read_file(src)
        if gdf.empty:
            reports.append({'layer_id':lid,'status':'EMPTY','features':0}); continue
        if gdf.crs is None: raise ValueError(f'{lid}: input CRS missing; assign only after source verification')
        source_crs=str(gdf.crs)
        # Keep a full source attribute snapshot before adding canonical columns.
        geom_name=gdf.geometry.name
        attrs=[c for c in gdf.columns if c != geom_name]
        source_keys=[]; uids=[]; attr_json=[]
        for idx, rec in gdf.iterrows():
            key=str(rec[row['feature_key']]) if row['feature_key'] and row['feature_key'] in gdf.columns else str(idx)
            source_keys.append(key); uids.append(stable_uid(lid,row['source_id'],key))
            attr_json.append(json.dumps({k:(v.item() if hasattr(v,'item') else v) for k,v in rec[attrs].to_dict().items()},default=str,sort_keys=True))
        gdf=gdf.copy(); gdf['source_feature_key']=source_keys; gdf['feature_uid']=uids; gdf['source_attributes_json']=attr_json
        invalid=~gdf.geometry.is_valid; invalid_count=int(invalid.sum())
        if invalid_count and not repair_invalid:
            raise ValueError(f'{lid}: {invalid_count} invalid geometries; inspect source or rerun with --repair-invalid and document repair')
        if invalid_count and repair_invalid:
            gdf.loc[invalid,gdf.geometry.name]=gdf.loc[invalid].geometry.apply(make_valid)
        empty_count=int(gdf.geometry.is_empty.sum()); null_count=int(gdf.geometry.isna().sum())
        if empty_count or null_count: raise ValueError(f'{lid}: null={null_count}, empty={empty_count} geometries; layer rejected')
        expected=row['geometry_type'].lower()
        actual=sorted(set(g.geom_type for g in gdf.geometry))
        if expected not in ('','any'):
            accepted={'polygon':['polygon','multipolygon'],'multipolygon':['polygon','multipolygon'],'point':['point','multipoint'],'linestring':['linestring','multilinestring'],'line':['linestring','multilinestring']}.get(expected,[expected])
            if not all(t.lower() in accepted for t in actual): raise ValueError(f'{lid}: geometry type mismatch expected {expected}, got {actual}')
        gdf['layer_id']=lid; gdf['source_id']=row['source_id']; gdf['source_url']=row['source_url']; gdf['source_vintage']=row['source_vintage']; gdf['license']=row['license']; gdf['source_crs']=source_crs; gdf['analysis_crs']=ANALYSIS_CRS; gdf['ingested_at_utc']=datetime.now(timezone.utc).isoformat()
        # Save exchange copy in 4326, then analysis copy in metric CRS.
        exchange=gdf.to_crs(EXCHANGE_CRS); analysis=gdf.to_crs(ANALYSIS_CRS)
        try:
            out=outdir/f'{lid}.parquet'; exchange.to_parquet(out,index=False); storage_format='GeoParquet'
        except ImportError:
            # Offline/minimal environments may not have PyArrow; retain a standards-based GeoPackage derivative.
            out=outdir/f'{lid}.gpkg'; exchange.to_file(out,layer=lid,driver='GPKG'); storage_format='GeoPackage fallback (install pyarrow for GeoParquet)'
        metric_area=float(analysis.geometry.area.sum()/1_000_000) if all(t.lower() in ('polygon','multipolygon') for t in actual) else None
        source_sha256=hashlib.sha256(src.read_bytes()).hexdigest()
        reports.append({'layer_id':lid,'status':'STANDARDIZED','input_path':str(src),'source_sha256':source_sha256,'output_path':str(out),'storage_format':storage_format,'features':len(gdf),'source_crs':source_crs,'exchange_crs':EXCHANGE_CRS,'analysis_crs':ANALYSIS_CRS,'geometry_types':actual,'invalid_before_repair':invalid_count,'total_area_km2_metric':metric_area,'feature_uid_unique':bool(exchange.feature_uid.is_unique)})
    report={'created_at_utc':datetime.now(timezone.utc).isoformat(),'analysis_crs':ANALYSIS_CRS,'layers':reports,'summary':{'standardized':sum(x['status']=='STANDARDIZED' for x in reports),'pending':sum(x['status']=='PENDING_INPUT' for x in reports),'missing':sum(x['status']=='MISSING_INPUT' for x in reports)}}
    (outdir.parent/'reports'/'phase1c_harmonization_report.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
    return report
if __name__=='__main__':
    p=argparse.ArgumentParser(); p.add_argument('--manifest',default='phase1c/config/layer_manifest.csv'); p.add_argument('--outdir',default='phase1c/data/standardized'); p.add_argument('--repair-invalid',action='store_true'); a=p.parse_args()
    try:
        r=run(Path(a.manifest),Path(a.outdir),a.repair_invalid); print(json.dumps(r,indent=2)); sys.exit(0 if r['summary']['missing']==0 else 2)
    except Exception as e: print(f'ERROR: {e}',file=sys.stderr); sys.exit(1)

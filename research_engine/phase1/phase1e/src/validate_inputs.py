#!/usr/bin/env python3
"""Fail-closed validation for Phase 1E raster manifest and analysis zones."""
import argparse, csv, hashlib, json
from pathlib import Path
import geopandas as gpd
import rasterio

REQUIRED = ['layer_id','product','product_version','epoch','temporal_status','variable','filename','source_url','crs','pixel_size_m','boundary_frame','boundary_release_id','license','status']

def sha256(path):
    h=hashlib.sha256()
    with open(path,'rb') as f:
        for block in iter(lambda:f.read(1024*1024), b''): h.update(block)
    return h.hexdigest()

def main():
    p=argparse.ArgumentParser()
    p.add_argument('--manifest', required=True)
    p.add_argument('--zones', required=True)
    p.add_argument('--report', default='phase1e/data/reports/input_validation.json')
    a=p.parse_args()
    manifest=Path(a.manifest)
    root=manifest.resolve().parents[1]
    rows=list(csv.DictReader(manifest.open(newline='',encoding='utf-8-sig')))
    errors=[]; checks=[]
    if not rows: errors.append('Manifest has no rows')
    ready_rows=[r for r in rows if r.get('status','').lower() in ('ready','approved_for_analysis')]
    if not ready_rows: errors.append('No raster rows are marked ready; exports must be downloaded and integrity-checked before analysis')
    for col in REQUIRED:
        if rows and col not in rows[0]: errors.append(f'Missing manifest column: {col}')
    for row in rows:
        if row.get('status','').lower() not in ('ready','approved_for_analysis'):
            checks.append({'layer_id':row.get('layer_id'),'status':'skipped','reason':'Manifest status is not ready/approved_for_analysis'})
            continue
        if not (row.get('sha256') or '').strip(): errors.append(f"Missing SHA-256 in manifest: {row.get('layer_id')}")
        if not (row.get('boundary_release_id') or '').strip(): errors.append(f"Missing boundary_release_id: {row.get('layer_id')}")
        f=Path(row['filename']); f=f if f.is_absolute() else root / f
        if not f.exists(): errors.append(f"Missing raster: {f}"); continue
        try:
            with rasterio.open(f) as ds:
                if ds.crs is None: errors.append(f"Raster has no CRS: {f}")
                if row.get('crs') and ds.crs and row['crs'] != ds.crs.to_string(): errors.append(f"CRS mismatch for {f}: manifest={row['crs']} actual={ds.crs}")
                actual_hash=sha256(f)
                if row.get('sha256') and row['sha256'] != actual_hash: errors.append(f"SHA-256 mismatch for {f}")
                if row.get('pixel_size_m') and ds.crs and ds.crs.is_projected:
                    expected=float(row['pixel_size_m'])
                    if any(abs(abs(x)-expected)>max(1.0,expected*0.02) for x in ds.res): errors.append(f"Pixel size mismatch for {f}: expected {expected}, actual {ds.res}")
                checks.append({'layer_id':row['layer_id'],'status':'checked','file':str(f),'crs':str(ds.crs),'resolution':list(ds.res),'bands':ds.count,'sha256':actual_hash})
        except Exception as e: errors.append(f'Cannot open {f}: {e}')
    zones=gpd.read_file(a.zones)
    if zones.empty: errors.append('Zones layer is empty')
    if zones.crs is None: errors.append('Zones layer has no CRS')
    if not zones.empty and not zones.geom_type.astype(str).isin(['Polygon','MultiPolygon']).all(): errors.append('Zones layer must contain Polygon/MultiPolygon geometries only')
    if 'zone_id' not in zones.columns: errors.append('Zones layer must contain unique zone_id')
    elif zones.zone_id.isna().any() or zones.zone_id.duplicated().any(): errors.append('zone_id must be non-null and unique')
    if 'boundary_status' not in zones.columns: errors.append('Zones layer must include boundary_status')
    elif not zones.boundary_status.astype(str).str.lower().eq('approved_for_research').all(): errors.append('All zones must have boundary_status=approved_for_research')
    if 'boundary_release_id' not in zones.columns or zones.boundary_release_id.isna().any(): errors.append('Zones must carry boundary_release_id')
    elif zones.boundary_release_id.nunique()!=1: errors.append('Zones must carry exactly one boundary_release_id per release')
    else:
        zone_release=zones.boundary_release_id.iloc[0]
        for row in ready_rows:
            if row.get('boundary_release_id') and row['boundary_release_id']!=zone_release: errors.append(f"Boundary release mismatch for {row.get('layer_id')}: raster={row['boundary_release_id']} zones={zone_release}")
    if zones.geometry.isna().any() or zones.geometry.is_empty.any() or (~zones.geometry.is_valid).any(): errors.append('Zones contain null, empty or invalid geometry')
    report={'status':'failed' if errors else 'passed','manifest':str(manifest),'zones':a.zones,'rows':len(rows),'checks':checks,'errors':errors}
    out=Path(a.report); out.parent.mkdir(parents=True,exist_ok=True); out.write_text(json.dumps(report,indent=2),encoding='utf-8')
    print(json.dumps(report,indent=2))
    raise SystemExit(1 if errors else 0)
if __name__=='__main__': main()

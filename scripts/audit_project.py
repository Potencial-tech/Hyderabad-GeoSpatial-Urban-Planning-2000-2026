#!/usr/bin/env python3
"""Inventory all project data and perform lightweight raster/vector/CSV/Excel QA."""
from pathlib import Path
import argparse, csv, hashlib, json, sys
from datetime import datetime, timezone
ROOT=Path(__file__).resolve().parents[1]
DATA_DIRS=['raw','interim','processed','outputs']


def sha256(p):
    h=hashlib.sha256()
    with p.open('rb') as f:
        for chunk in iter(lambda:f.read(1024*1024),b''): h.update(chunk)
    return h.hexdigest()

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('--quick',action='store_true',help='Inventory only; do not open geospatial files')
    args=ap.parse_args()
    rows=[]
    for d in DATA_DIRS:
        base=ROOT/d
        for p in base.rglob('*'):
            if not p.is_file() or p.name=='.gitkeep': continue
            row={'relative_path':str(p.relative_to(ROOT)).replace('\\','/'),'extension':p.suffix.lower(),
                 'size_bytes':p.stat().st_size,'sha256':sha256(p),'audit_status':'INVENTORIED','audit_notes':''}
            if not args.quick:
                ext=p.suffix.lower()
                try:
                    if ext in ('.tif','.tiff'):
                        import rasterio
                        with rasterio.open(p) as ds:
                            row.update(crs=str(ds.crs),width=ds.width,height=ds.height,count=ds.count,
                                       nodata=str(ds.nodata),bounds=str(tuple(ds.bounds)),resolution=str(ds.res))
                            row['audit_status']='RASTER_OPENED'
                    elif ext in ('.gpkg','.shp','.geojson','.json'):
                        import geopandas as gpd
                        gdf=gpd.read_file(p)
                        row.update(crs=str(gdf.crs),feature_count=len(gdf),geometry_valid_pct=(float(gdf.geometry.is_valid.mean()*100) if len(gdf) else None),
                                   empty_geometry_count=int(gdf.geometry.is_empty.sum()) if len(gdf) else 0)
                        row['audit_status']='VECTOR_OPENED'
                    elif ext=='.csv':
                        import pandas as pd
                        df=pd.read_csv(p,nrows=100000)
                        row.update(row_count_sample=len(df),column_count=len(df.columns),columns='|'.join(map(str,df.columns)))
                        row['audit_status']='TABULAR_OPENED'
                    elif ext in ('.xlsx','.xlsm'):
                        import pandas as pd
                        xls=pd.ExcelFile(p)
                        row.update(sheet_names='|'.join(xls.sheet_names))
                        row['audit_status']='WORKBOOK_OPENED'
                except Exception as e:
                    row['audit_status']='QA_ERROR'; row['audit_notes']=repr(e)
            rows.append(row)
    out=ROOT/'metadata/file_inventory_sha256.csv'; out.parent.mkdir(parents=True,exist_ok=True)
    fields=sorted({k for r in rows for k in r}) or ['relative_path']
    with out.open('w',newline='',encoding='utf-8-sig') as f:
        w=csv.DictWriter(f,fieldnames=fields); w.writeheader(); w.writerows(rows)
    summary={'generated_utc':datetime.now(timezone.utc).isoformat(),'file_count':len(rows),
             'total_bytes':sum(r['size_bytes'] for r in rows),'status_counts':{s:sum(r['audit_status']==s for r in rows) for s in sorted(set(r['audit_status'] for r in rows))}}
    (ROOT/'metadata/qa_summary.json').write_text(json.dumps(summary,indent=2),encoding='utf-8')
    print(json.dumps(summary,indent=2)); print(f'Inventory: {out}')
if __name__=='__main__': main()

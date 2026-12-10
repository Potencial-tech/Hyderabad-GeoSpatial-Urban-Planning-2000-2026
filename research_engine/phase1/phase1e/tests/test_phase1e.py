import csv, json, subprocess, sys
from pathlib import Path
import geopandas as gpd
import numpy as np
import rasterio
from rasterio.transform import from_origin
from shapely.geometry import box

ROOT=Path(__file__).resolve().parents[1]


def make_inputs(tmp_path, approved=True):
    ras=tmp_path/'built.tif'
    arr=np.array([[10000,10000],[10000,10000]],dtype='float32')
    with rasterio.open(ras,'w',driver='GTiff',height=2,width=2,count=1,dtype='float32',crs='EPSG:32644',transform=from_origin(500000,1900000,100,100),nodata=-9999) as dst: dst.write(arr,1)
    zones=gpd.GeoDataFrame({'zone_id':['Z1'],'boundary_status':['approved_for_research' if approved else 'candidate'],'boundary_release_id':['R1']},geometry=[box(500000,1899800,500200,1900000)],crs='EPSG:32644')
    zonefile=tmp_path/'zones.gpkg'; zones.to_file(zonefile,driver='GPKG')
    manifest=tmp_path/'manifest.csv'
    row={'layer_id':'L1','product':'GHSL-BUILT-S','product_version':'R2023A','epoch':'2000','temporal_status':'modelled_historical_estimate','variable':'built_surface_m2','filename':str(ras),'source_url':'https://example.org','crs':'EPSG:32644','pixel_size_m':'100','boundary_frame':'hmda2008','boundary_release_id':'R1','license':'test','status':'ready','band':'1'}
    with manifest.open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=row.keys()); w.writeheader(); w.writerow(row)
    return manifest,zonefile


def test_compute_zonal_baseline_synthetic(tmp_path):
    manifest,zones=make_inputs(tmp_path,True)
    out=tmp_path/'out'
    subprocess.run([sys.executable,str(ROOT/'src/compute_zonal_baseline.py'),'--manifest',str(manifest),'--zones',str(zones),'--out',str(out)],check=True)
    import pandas as pd
    df=pd.read_csv(out/'zonal_baseline_long.csv')
    assert len(df)==1
    assert abs(df.iloc[0].built_up_km2-0.04)<1e-9
    assert df.iloc[0].qa_status=='pass'


def test_compute_fails_closed_for_unapproved_boundary(tmp_path):
    manifest,zones=make_inputs(tmp_path,False)
    out=tmp_path/'out'
    result=subprocess.run([sys.executable,str(ROOT/'src/compute_zonal_baseline.py'),'--manifest',str(manifest),'--zones',str(zones),'--out',str(out)],capture_output=True,text=True)
    assert result.returncode != 0
    assert 'FAIL-CLOSED' in result.stderr

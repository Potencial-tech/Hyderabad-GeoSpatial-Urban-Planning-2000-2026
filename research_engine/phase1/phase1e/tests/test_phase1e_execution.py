import csv, subprocess, sys
from pathlib import Path
import geopandas as gpd
import numpy as np
import rasterio
from rasterio.transform import from_origin
from shapely.geometry import box

ROOT=Path(__file__).resolve().parents[1]


def test_manifest_is_fully_populated_but_fail_closed():
    subprocess.run([sys.executable,str(ROOT/'src/populate_raster_manifest.py')],check=True)
    rows=list(csv.DictReader((ROOT/'config/raster_manifest.csv').open()))
    assert len(rows)==30
    assert all(r['status']=='pending_boundary_and_export' for r in rows)
    assert all(not r['sha256'] and not r['boundary_release_id'] for r in rows)


def test_manifest_integrity_reports_pending_without_fabricating_hashes(tmp_path):
    manifest=ROOT/'config/raster_manifest.csv'; report=tmp_path/'integrity.json'
    run=subprocess.run([sys.executable,str(ROOT/'src/verify_raster_manifest.py'),'--manifest',str(manifest),'--report',str(report)],capture_output=True,text=True)
    assert run.returncode==0
    import json
    data=json.loads(report.read_text())
    assert data['status']=='blocked_pending_inputs'
    assert data['pending_count']==30 and data['verified_count']==0


def test_dynamic_world_zonal_confidence_sensitivity(tmp_path):
    names=['water','trees','grass','flooded_vegetation','crops','shrub_and_scrub','built','bare','snow_and_ice','label_from_mean_probabilities','top_probability','label_conf_50','label_conf_60','label_conf_70']
    arr=np.zeros((14,2,2),dtype='float32')
    arr[10]=[ [0.9,0.8],[0.7,0.4] ]
    arr[9]=[[0,1],[2,3]]
    arr[11]=[[0,1],[2,3]]
    arr[12]=[[0,1],[2,-9999]]
    arr[13]=[[0,1],[-9999,-9999]]
    for i in range(9): arr[i]=0.1
    ras=tmp_path/'dw.tif'
    with rasterio.open(ras,'w',driver='GTiff',height=2,width=2,count=14,dtype='float32',crs='EPSG:32644',transform=from_origin(500000,1900020,10,10),nodata=-9999) as ds:
        ds.write(arr)
        for i,n in enumerate(names,1): ds.set_band_description(i,n)
    zones=gpd.GeoDataFrame({'zone_id':['Z1'],'boundary_status':['approved_for_research'],'boundary_release_id':['REL1']},geometry=[box(500000,1900000,500020,1900020)],crs='EPSG:32644')
    zp=tmp_path/'zones.gpkg'; zones.to_file(zp,driver='GPKG')
    manifest=tmp_path/'manifest.csv'
    row={'layer_id':'DW1','product':'DYNAMIC-WORLD','product_version':'V1','epoch':'2024','temporal_status':'annual','variable':'landcover_probabilities_and_labels','filename':str(ras),'source_url':'https://example.org','source_citation':'test','crs':'EPSG:32644','pixel_size_m':'10','nodata':'-9999','confidence_threshold':'0.5;0.6;0.7','boundary_frame':'hmda2008','boundary_release_id':'REL1','license':'test','sha256':'','processing_notes':'test','status':'ready','band':'all'}
    with manifest.open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=row.keys());w.writeheader();w.writerow(row)
    out=tmp_path/'out'
    subprocess.run([sys.executable,str(ROOT/'src/compute_landcover_zonal.py'),'--manifest',str(manifest),'--zones',str(zp),'--out',str(out)],check=True)
    import pandas as pd
    df=pd.read_csv(out/'landcover_class_share.csv')
    assert set(df.confidence_threshold)=={0.5,0.6,0.7}
    for t in [0.5,0.6,0.7]:
        subset=df[df.confidence_threshold==t]
        total=subset.class_share_of_confident_pixels_pct.sum()
        assert abs(total-100)<1e-8

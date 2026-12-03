#!/usr/bin/env python3
"""Create a Landsat scene metadata catalogue for an AOI using Planetary Computer STAC."""
import argparse,csv,json
from pathlib import Path
from pystac_client import Client
import planetary_computer
ROOT=Path(__file__).resolve().parents[1]
STAC='https://planetarycomputer.microsoft.com/api/stac/v1'
COLS=['landsat-c2-l2']
def main():
 p=argparse.ArgumentParser(); p.add_argument('--aoi',required=True);p.add_argument('--start',default='2000-01-01');p.add_argument('--end',default='2026-12-03');p.add_argument('--limit',type=int,default=2000);p.add_argument('--cloud-max',type=float,default=70);a=p.parse_args()
 import geopandas as gpd
 g=gpd.read_file(a.aoi).to_crs(4326); geom=g.geometry.unary_union.__geo_interface__
 client=Client.open(STAC); search=client.search(collections=COLS,intersects=geom,datetime=f'{a.start}T00:00:00Z/{a.end}T23:59:59Z',max_items=a.limit)
 out=ROOT/'metadata/landsat_scene_catalog.jsonl'; out.parent.mkdir(exist_ok=True,parents=True); n=0
 with out.open('w',encoding='utf-8') as f:
  for it in search.items():
   pr=it.properties;cc=pr.get('eo:cloud_cover')
   if cc is not None and cc>a.cloud_max: continue
   rec={'collection':it.collection_id,'id':it.id,'datetime':pr.get('datetime'),'cloud_cover':cc,'platform':pr.get('platform'),'instruments':pr.get('instruments'),'proj:epsg':pr.get('proj:epsg'),'proj:shape':pr.get('proj:shape'),'assets':{k:{'href':v.href,'type':v.media_type,'roles':v.roles} for k,v in it.assets.items()}}
   f.write(json.dumps(rec)+'\n');n+=1
 print(f'{n} scenes recorded: {out}')
if __name__=='__main__':main()

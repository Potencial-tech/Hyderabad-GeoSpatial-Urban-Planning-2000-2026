import json, time, requests
from pathlib import Path
from datetime import datetime, timezone
ROOT=Path(__file__).resolve().parents[1]
# Provisional Hyderabad search envelope, WGS84. Replace by certified AOI before final extraction.
S,W,N,E=16.3,76.8,18.3,78.8
query=f'''[out:json][timeout:180];(way[highway]({S},{W},{N},{E}););out geom;'''
url='https://overpass-api.de/api/interpreter'
out=ROOT/'raw/osm/hyderabad_provisional_roads.geojson'
out.parent.mkdir(parents=True,exist_ok=True)
r=requests.post(url,data={'data':query},timeout=240,headers={'User-Agent':'HMR-Research-Phase0.2.1/1.0'})
r.raise_for_status(); data=r.json()
features=[]
for el in data.get('elements',[]):
    if el.get('type')!='way' or 'geometry' not in el: continue
    coords=[[p['lon'],p['lat']] for p in el['geometry']]
    if len(coords)>=2:
        features.append({'type':'Feature','id':el['id'],'properties':el.get('tags',{}),'geometry':{'type':'LineString','coordinates':coords}})
fc={'type':'FeatureCollection','name':'OSM roads provisional Hyderabad bbox','features':features}
out.write_text(json.dumps(fc),encoding='utf-8')
log=ROOT/'logs/acquisition_log.csv'; log.parent.mkdir(parents=True,exist_ok=True)
new=not log.exists()
with log.open('a',encoding='utf-8') as f:
    if new:f.write('timestamp_utc,source,item_id,action,status,details\n')
    f.write(f'{datetime.now(timezone.utc).isoformat()},OpenStreetMap Overpass,NA,ROAD_EXTRACT,DOWNLOADED,{len(features)} road ways; provisional bbox only\n')
print(f'Wrote {len(features)} road ways to {out}')

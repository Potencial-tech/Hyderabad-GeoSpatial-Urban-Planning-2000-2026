#!/usr/bin/env python3
"""Download candidate ArcGIS REST layers with metadata, pagination and checksums."""
import argparse, hashlib, json, time
from pathlib import Path
import requests
from shapely.geometry import Polygon, MultiPolygon, mapping, Point

ROOT=Path(__file__).resolve().parents[2]
SOURCES=json.loads((ROOT/'phase1d/config/arcgis_sources.json').read_text())
OUT=ROOT/'phase1d/data/raw/arcgis'
SESSION=requests.Session(); SESSION.headers.update({'User-Agent':'Hyderabad-Metropolitan-Research/1.4 (boundary reconciliation)'})

def esri_geometry(g):
    if not g: return None
    if 'x' in g and 'y' in g: return {'type':'Point','coordinates':[g['x'],g['y']]}
    if 'paths' in g:
        return {'type':'LineString','coordinates':g['paths'][0]} if len(g['paths'])==1 else {'type':'MultiLineString','coordinates':g['paths']}
    if 'rings' in g:
        def signed(r): return sum(r[i][0]*r[i+1][1]-r[i+1][0]*r[i][1] for i in range(len(r)-1))/2
        shells=[r for r in g['rings'] if signed(r)<0]
        holes=[r for r in g['rings'] if signed(r)>=0]
        shell_polys=[Polygon(r) for r in shells]; assigned=[[] for _ in shells]
        for h in holes:
            p=Point(h[0]); owners=[i for i,s in enumerate(shell_polys) if s.covers(p)]
            if owners: assigned[min(owners,key=lambda i:shell_polys[i].area)].append(h)
        polys=[Polygon(shells[i],assigned[i]) for i in range(len(shells))]
        polys=[p for p in polys if not p.is_empty]
        if not polys:return None
        return mapping(polys[0] if len(polys)==1 else MultiPolygon(polys))
    return None

def download(key, batch_size=None):
    spec=SOURCES[key]; url=spec['url']; OUT.mkdir(parents=True,exist_ok=True)
    mdres=SESSION.get(url,params={'f':'pjson'},timeout=90); mdres.raise_for_status(); md=mdres.json()
    if md.get('error'): raise RuntimeError(md['error'])
    limit=batch_size or int(md.get('maxRecordCount') or 1000)
    qurl=url.rstrip('/')+'/query'
    idres=SESSION.get(qurl,params={'where':'1=1','returnIdsOnly':'true','f':'json'},timeout=120); idres.raise_for_status(); ids=idres.json().get('objectIds')
    if ids is None: raise RuntimeError('ArcGIS service did not return objectIds')
    feats=[]; raw_features=[]
    for start in range(0,len(ids),limit):
        batch=ids[start:start+limit]
        rr=SESSION.get(qurl,params={'objectIds':','.join(map(str,batch)),'outFields':'*','returnGeometry':'true','outSR':'4326','f':'json'},timeout=180)
        rr.raise_for_status(); payload=rr.json()
        if payload.get('error'): raise RuntimeError(payload['error'])
        raw_features.extend(payload.get('features',[]))
        for f in payload.get('features',[]):
            geom=esri_geometry(f.get('geometry'))
            if geom: feats.append({'type':'Feature','properties':f.get('attributes') or {},'geometry':geom})
        time.sleep(.12)
    fc={'type':'FeatureCollection','name':key,'features':feats}
    raw=OUT/f'{key}.esrijson.json'; geo=OUT/f'{key}.geojson'; meta=OUT/f'{key}.metadata.json'
    raw.write_text(json.dumps({'metadata':md,'features':raw_features},ensure_ascii=False),encoding='utf-8')
    geo.write_text(json.dumps(fc,ensure_ascii=False),encoding='utf-8')
    digest=hashlib.sha256(geo.read_bytes()).hexdigest()
    report={'key':key,'url':url,'description':spec['description'],'object_id_count':len(ids),'downloaded_feature_count':len(feats),'geometry_type':md.get('geometryType'),'source_spatial_reference':md.get('sourceSpatialReference') or md.get('extent',{}).get('spatialReference'),'fields':md.get('fields',[]),'max_record_count':md.get('maxRecordCount'),'downloaded_at_utc':time.strftime('%Y-%m-%dT%H:%M:%SZ',time.gmtime()),'geojson_path':str(geo.relative_to(ROOT)),'sha256':digest,'legal_authority_status':'CANDIDATE_ONLY'}
    meta.write_text(json.dumps(report,indent=2),encoding='utf-8')
    return report

def main():
    p=argparse.ArgumentParser(); p.add_argument('--layers',nargs='+',choices=sorted(SOURCES),default=['tgrac_village_gwp']); p.add_argument('--batch-size',type=int)
    a=p.parse_args(); results=[]
    for k in a.layers:
        try: results.append({'status':'DOWNLOADED',**download(k,a.batch_size)})
        except Exception as e: results.append({'key':k,'status':'FAILED','error':str(e)})
    report=ROOT/'phase1d/data/reports/arcgis_acquisition_report.json'; report.parent.mkdir(parents=True,exist_ok=True); report.write_text(json.dumps(results,indent=2),encoding='utf-8')
    print(json.dumps(results,indent=2))
    if any(x['status']=='FAILED' for x in results): raise SystemExit(2)
if __name__=='__main__': main()

#!/usr/bin/env python3
"""Geometry QA diagnostics; deliberately does not issue legal certification."""
import argparse,json,hashlib,sys
from pathlib import Path
import geopandas as gpd
from shapely.ops import unary_union

def run(frame,path,report):
    src=Path(path);g=gpd.read_file(src)
    if g.empty: raise ValueError('No features in candidate boundary layer')
    if g.crs is None: raise ValueError('Missing CRS')
    null=int(g.geometry.isna().sum());empty=int(g.geometry.is_empty.sum());invalid=int((~g.geometry.is_valid).sum())
    if null or empty: raise ValueError(f'Null/empty geometry: null={null}, empty={empty}')
    metric=g.to_crs('EPSG:32644'); geom=unary_union(metric.geometry)
    overlaps=[]
    # Pairwise overlap diagnostics for source polygons. For administrative tessellations
    # any positive-area overlaps should be reviewed; touching boundaries are acceptable.
    if len(metric)<=5000:
        sidx=metric.sindex
        for i,geom_i in enumerate(metric.geometry):
            for j in sidx.query(geom_i,predicate='intersects'):
                j=int(j)
                if j<=i: continue
                area=geom_i.intersection(metric.geometry.iloc[j]).area
                if area>1.0: overlaps.append({'feature_i':i,'feature_j':j,'overlap_m2':round(float(area),3)})
    result={'frame':frame,'input':str(src),'sha256':hashlib.sha256(src.read_bytes()).hexdigest(),'feature_count':len(g),'crs':str(g.crs),'geometry_types':sorted(g.geom_type.astype(str).unique().tolist()),'null_geometries':null,'empty_geometries':empty,'invalid_geometries':invalid,'duplicate_geometries':int(g.geometry.astype(str).duplicated().sum()),'bounds_exchange_crs':g.to_crs('EPSG:4326').total_bounds.tolist(),'area_union_km2_epsg32644':float(geom.area/1e6),'area_sum_km2_epsg32644':float(metric.geometry.area.sum()/1e6),'overlap_pairs_over_1m2':overlaps[:1000],'overlap_pair_count':len(overlaps),'validity':'PASS' if invalid==0 and len(overlaps)==0 else 'REVIEW_REQUIRED','legal_certification':'NOT_GRANTED_BY_AUTOMATED_QA'}
    Path(report).parent.mkdir(parents=True,exist_ok=True);Path(report).write_text(json.dumps(result,indent=2),encoding='utf-8')
    return result

def main():
    p=argparse.ArgumentParser();p.add_argument('--frame',required=True);p.add_argument('--polygons',required=True);p.add_argument('--report',required=True);a=p.parse_args()
    try:
        r=run(a.frame,a.polygons,a.report);print(json.dumps(r,indent=2));sys.exit(0 if r['validity']=='PASS' else 3)
    except Exception as e:print(f'QA FAILED: {e}',file=sys.stderr);sys.exit(2)
if __name__=='__main__':main()

#!/usr/bin/env python3
"""Strictly match Gazette village schedules to candidate village polygons."""
import argparse,csv,json,re,sys,hashlib
from pathlib import Path
import geopandas as gpd
ROOT=Path(__file__).resolve().parents[2]
def norm(v): return re.sub(r'[^a-z0-9]+','',str(v or '').strip().lower())
def read_csv(p):
    with open(p,encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f))
def choose(cols,explicit,candidates,label):
    if explicit:
        if explicit not in cols: raise ValueError(f'{label} field {explicit!r} not found; columns={list(cols)}')
        return explicit
    lookup={norm(c):c for c in cols}
    for x in candidates:
        if norm(x) in lookup:return lookup[norm(x)]
    raise ValueError(f'Could not identify {label} field; pass explicit --{label}-field. Available={list(cols)}')
def key_code(v): return re.sub(r'\D','',str(v or ''))
def match(frame,schedule,polygons,outdir,code_field=None,district_field=None,mandal_field=None,village_field=None):
    rows=read_csv(schedule)
    if not rows: raise ValueError('Gazette schedule is empty')
    required={'district','mandal','village'}
    if not required.issubset(rows[0]): raise ValueError(f'Schedule must contain {sorted(required)}')
    if any((r.get('schedule_status') or '').upper()=='TEMPLATE_ONLY' or not all((r.get(k) or '').strip() for k in required) for r in rows):
        raise ValueError('Schedule contains TEMPLATE_ONLY or blank district/mandal/village row')
    codes=[key_code(r.get('village_code_optional') or r.get('village_code')) for r in rows]
    supplied=[c for c in codes if c]
    if supplied and len(supplied)!=len(rows): raise ValueError('Village codes are only partially populated; either complete all codes or remove code column values after documented decision')
    if supplied and len(set(supplied))!=len(supplied): raise ValueError('Duplicate village codes in Gazette schedule')
    gdf=gpd.read_file(polygons)
    if gdf.empty: raise ValueError('Polygon source is empty')
    if gdf.crs is None: raise ValueError('Polygon source CRS is missing; assign only after source verification')
    c_d=choose(gdf.columns,district_field,['District','Dist_Name','District_Name','District_T'],'district')
    c_m=choose(gdf.columns,mandal_field,['Subdistt','Mandal','Mandal_Name','Mandal_T','Sub_District'],'mandal')
    c_v=choose(gdf.columns,village_field,['V_Name','Village','Village_Name','Village_T','VILLAGE','Village Name'],'village')
    c_code=None
    if supplied:
        c_code=choose(gdf.columns,code_field,['villcode','Village_Code','village_code','Census_Village_Code','LGD_Village_Code'],'code')
        source_codes=gdf[c_code].map(key_code)
        if (source_codes=='').any(): raise ValueError('Source village code field has blank values')
        if source_codes.duplicated().any(): raise ValueError('Source village codes are not unique; resolve source schema before matching')
        index={v:i for i,v in enumerate(source_codes)}
    else:
        gdf['_match_key']=gdf[c_d].map(norm)+'|'+gdf[c_m].map(norm)+'|'+gdf[c_v].map(norm)
        if gdf['_match_key'].duplicated().any(): raise ValueError('Duplicate district/mandal/village source keys; code-based reconciliation is required')
        index={v:i for i,v in enumerate(gdf['_match_key'])}
    selected=[]; audit=[]; unmatched=[]
    for r in rows:
        if supplied: k=key_code(r.get('village_code_optional') or r.get('village_code')); i=index.get(k); method='VILLAGE_CODE'
        else: k=norm(r['district'])+'|'+norm(r['mandal'])+'|'+norm(r['village']); i=index.get(k); method='DISTRICT_MANDAL_VILLAGE_EXACT_NORMALIZED'
        if i is None: unmatched.append(r); audit.append({**r,'match_status':'UNMATCHED','match_method':method,'source_index':''})
        else: selected.append(i); audit.append({**r,'match_status':'MATCHED','match_method':method,'source_index':i})
    if unmatched:
        outdir.mkdir(parents=True,exist_ok=True)
        with (outdir/f'{frame}_unmatched.csv').open('w',encoding='utf-8',newline='') as f:
            w=csv.DictWriter(f,fieldnames=list(unmatched[0]));w.writeheader();w.writerows(unmatched)
        raise ValueError(f'{len(unmatched)} schedule rows unmatched; see {frame}_unmatched.csv')
    if len(set(selected))!=len(selected): raise ValueError('Multiple schedule rows selected the same source polygon')
    chosen=gdf.iloc[selected].copy()
    # Excluded 36 list check is name-based only as a warning until official codes are reconciled.
    exclusion_check={'provided':False,'name_matches':[]}
    if frame=='hmr2025' and args_excluded:
        ex=read_csv(args_excluded); exkeys={norm(r['district'])+'|'+norm(r['mandal'])+'|'+norm(r['village']) for r in ex}
        selected_keys={norm(r['district'])+'|'+norm(r['mandal'])+'|'+norm(r['village']) for r in rows}
        overlaps=sorted(exkeys & selected_keys)
        exclusion_check={'provided':True,'excluded_rows':len(ex),'name_matches':overlaps}
        if overlaps: raise ValueError(f'HMR schedule overlaps {len(overlaps)} transcribed excluded-village names; reconcile official codes and legal scope before proceeding: {overlaps[:10]}')
    outdir.mkdir(parents=True,exist_ok=True)
    selected_path=outdir/f'{frame}_selected_villages.gpkg'
    chosen.to_file(selected_path,layer=frame,driver='GPKG')
    with (outdir/f'{frame}_schedule_match_audit.csv').open('w',encoding='utf-8',newline='') as f:
        fields=list(audit[0]);w=csv.DictWriter(f,fieldnames=fields);w.writeheader();w.writerows(audit)
    report={'frame':frame,'schedule_path':str(schedule),'schedule_sha256':hashlib.sha256(Path(schedule).read_bytes()).hexdigest(),'polygon_source':str(polygons),'polygon_source_sha256':hashlib.sha256(Path(polygons).read_bytes()).hexdigest(),'schedule_rows':len(rows),'matched_rows':len(selected),'unmatched_rows':len(unmatched),'source_features':len(gdf),'source_crs':str(gdf.crs),'match_method':audit[0]['match_method'],'source_fields':{'district':c_d,'mandal':c_m,'village':c_v,'village_code':c_code},'excluded_village_check':exclusion_check,'selected_output':str(selected_path),'status':'MATCHED_PENDING_GEOMETRY_QA_AND_HUMAN_REVIEW'}
    (outdir/f'{frame}_reconciliation_report.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
    return report
args_excluded=None
def main():
    global args_excluded
    p=argparse.ArgumentParser();p.add_argument('--frame',choices=['hmda2008','hmr2025'],required=True);p.add_argument('--schedule',required=True);p.add_argument('--polygons',required=True);p.add_argument('--outdir',default='phase1d/data/processed');p.add_argument('--code-field');p.add_argument('--district-field');p.add_argument('--mandal-field');p.add_argument('--village-field');p.add_argument('--excluded');a=p.parse_args();args_excluded=a.excluded
    try: print(json.dumps(match(a.frame,Path(a.schedule),Path(a.polygons),Path(a.outdir),a.code_field,a.district_field,a.mandal_field,a.village_field),indent=2))
    except Exception as e: print(f'RECONCILIATION FAILED: {e}',file=sys.stderr);raise SystemExit(2)
if __name__=='__main__':main()

from pathlib import Path
import argparse, csv, json, sys
REQUIRED = {'layer_id','display_name','input_path','source_id','source_url','source_vintage','license','source_crs','geometry_type','feature_key','notes'}
def validate(path):
    rows=[]; errors=[]; seen=set()
    with open(path, newline='', encoding='utf-8-sig') as f:
        reader=csv.DictReader(f)
        if not REQUIRED.issubset(reader.fieldnames or []):
            return {'ok':False,'errors':[f'Missing columns: {sorted(REQUIRED-set(reader.fieldnames or []))}'],'rows':0}
        for n,row in enumerate(reader, start=2):
            lid=row['layer_id'].strip()
            if not lid: errors.append(f'Row {n}: empty layer_id')
            if lid in seen: errors.append(f'Row {n}: duplicate layer_id {lid}')
            seen.add(lid)
            if not row['source_id'].strip() or not row['source_url'].strip(): errors.append(f'Row {n}: source_id/source_url required')
            rows.append(row)
    return {'ok':not errors,'errors':errors,'rows':len(rows),'pending_inputs':sum(not r['input_path'].strip() for r in rows)}
if __name__=='__main__':
    p=argparse.ArgumentParser(); p.add_argument('--manifest',default='phase1c/config/layer_manifest.csv'); a=p.parse_args()
    result=validate(a.manifest); print(json.dumps(result,indent=2)); sys.exit(0 if result['ok'] else 1)

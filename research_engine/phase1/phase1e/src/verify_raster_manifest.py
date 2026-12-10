#!/usr/bin/env python3
"""Verify raster file existence, metadata and SHA-256 against the Phase 1E manifest."""
import argparse, csv, hashlib, json
from pathlib import Path
import rasterio

ROOT = Path(__file__).resolve().parents[1]

def sha256(path):
    h=hashlib.sha256()
    with path.open('rb') as f:
        for chunk in iter(lambda:f.read(1024*1024), b''):
            h.update(chunk)
    return h.hexdigest()

def main():
    p=argparse.ArgumentParser()
    p.add_argument('--manifest',default=str(ROOT/'config/raster_manifest.csv'))
    p.add_argument('--report',default=str(ROOT/'data/reports/raster_integrity_report.json'))
    a=p.parse_args(); manifest=Path(a.manifest); root=manifest.resolve().parents[1]
    rows=list(csv.DictReader(manifest.open(newline='',encoding='utf-8-sig')))
    checks=[]; errors=[]; pending=0
    for r in rows:
        if r.get('status','').lower() not in ('ready','approved_for_analysis'):
            pending+=1; checks.append({'layer_id':r.get('layer_id'),'status':'pending','reason':r.get('status')}); continue
        fp=Path(r['filename']); fp=fp if fp.is_absolute() else root/fp
        if not fp.exists(): errors.append(f"Missing raster for {r['layer_id']}: {fp}"); continue
        if not (r.get('sha256') or '').strip():
            errors.append(f"Ready raster has no SHA-256 in manifest: {r.get('layer_id')}")
            continue
        try:
            digest=sha256(fp)
            with rasterio.open(fp) as ds:
                if ds.crs is None: errors.append(f"Missing CRS: {r['layer_id']}")
                if r.get('crs') and ds.crs and ds.crs.to_string()!=r['crs']: errors.append(f"CRS mismatch: {r['layer_id']} manifest={r['crs']} actual={ds.crs}")
                if r.get('sha256') and r['sha256']!=digest: errors.append(f"SHA-256 mismatch: {r['layer_id']}")
                checks.append({'layer_id':r['layer_id'],'status':'verified','path':str(fp),'sha256':digest,'crs':str(ds.crs),'resolution':list(ds.res),'bands':ds.count,'band_descriptions':list(ds.descriptions)})
        except Exception as e: errors.append(f"Unreadable raster {r['layer_id']}: {e}")
    report={'status':'failed' if errors else ('blocked_pending_inputs' if pending else 'passed'),'manifest':str(manifest),'record_count':len(rows),'verified_count':sum(x['status']=='verified' for x in checks),'pending_count':pending,'errors':errors,'checks':checks}
    out=Path(a.report); out.parent.mkdir(parents=True,exist_ok=True); out.write_text(json.dumps(report,indent=2),encoding='utf-8')
    print(json.dumps(report,indent=2))
    raise SystemExit(1 if errors else 0)
if __name__=='__main__': main()

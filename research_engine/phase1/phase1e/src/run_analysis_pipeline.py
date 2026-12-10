#!/usr/bin/env python3
"""Run the Phase 1E post-export validation and analysis pipeline in safe order."""
import argparse, csv, json, subprocess, sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]

def run(cmd):
    print('\n>>>',' '.join(map(str,cmd)))
    subprocess.run(list(map(str,cmd)),check=True)

def main():
    p=argparse.ArgumentParser()
    p.add_argument('--manifest',default=str(ROOT/'config/raster_manifest.csv'))
    p.add_argument('--zones',required=True,help='Approved polygon GeoPackage with zone_id, boundary_status and boundary_release_id')
    p.add_argument('--out',default=str(ROOT/'data/processed'))
    p.add_argument('--maps',default=str(ROOT/'data/maps'))
    a=p.parse_args(); manifest=Path(a.manifest); out=Path(a.out); maps=Path(a.maps)
    rows=list(csv.DictReader(manifest.open(newline='',encoding='utf-8-sig')))
    ready=[r for r in rows if r.get('status','').lower() in ('ready','approved_for_analysis')]
    if not ready: raise SystemExit('BLOCKED: no raster records are marked ready. Acquire approved boundary, run GEE exports, populate SHA-256 values, then rerun.')
    # Every ready record must have a verified checksum before downstream analysis.
    integrity=ROOT/'data/reports/raster_integrity_report.json'
    run([sys.executable,ROOT/'src/verify_raster_manifest.py','--manifest',manifest,'--report',integrity])
    integrity_data=json.loads(integrity.read_text())
    if integrity_data.get('errors') or integrity_data.get('verified_count')!=len(ready):
        raise SystemExit('BLOCKED: raster integrity report is not fully verified.')
    validation=ROOT/'data/reports/input_validation.json'
    run([sys.executable,ROOT/'src/validate_inputs.py','--manifest',manifest,'--zones',a.zones,'--report',validation])
    products={r.get('product') for r in ready}
    if products.intersection({'GHSL-BUILT-S','GHSL-POP'}):
        run([sys.executable,ROOT/'src/compute_zonal_baseline.py','--manifest',manifest,'--zones',a.zones,'--out',out])
    if 'DYNAMIC-WORLD' in products:
        run([sys.executable,ROOT/'src/compute_landcover_zonal.py','--manifest',manifest,'--zones',a.zones,'--out',out])
    if 'GHSL-BUILT-S' in products:
        run([sys.executable,ROOT/'src/compute_builtup_sensitivity.py','--manifest',manifest,'--zones',a.zones,'--out',out])
    run([sys.executable,ROOT/'src/render_epoch_maps.py','--manifest',manifest,'--out',maps])
    print(json.dumps({'status':'completed','ready_rasters':len(ready),'products':sorted(products),'output_directory':str(out),'map_directory':str(maps)},indent=2))
if __name__=='__main__':main()

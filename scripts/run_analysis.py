#!/usr/bin/env python3
"""Run reproducible descriptive checks and derive Landsat indices where inputs exist.

The script deliberately refuses to run spatial clipping/aggregation until certified
boundary GeoJSONs are placed in raw/boundaries/ and configured below.
"""
from pathlib import Path
import argparse, json, sys
ROOT=Path(__file__).resolve().parents[1]

BOUNDARY_MANIFEST = ROOT / 'metadata/boundary_certification.json'
BOUNDARY_FILES = {
    'HMDA_2008': 'raw/boundaries/HMDA_2008_CERTIFIED.geojson',
    'HMR_2025': 'raw/boundaries/HMR_2025_CERTIFIED.geojson',
}
REQUIRED_BOUNDARY_CHECKS = {
    'HMDA_2008': (
        'official_schedule_complete',
        'administrative_units_reconciled',
        'unique_geometry_matches_reviewed',
        'geometry_topology_valid',
        'area_reconciled',
    ),
    'HMR_2025': (
        'included_schedule_has_1355_unique_rows',
        'schedule_covers_104_mandals_and_11_districts',
        'unique_geometry_matches_reviewed',
        '36_excluded_villages_absent',
        'geometry_topology_valid',
        'area_reconciled',
    ),
}

def non_placeholder_files(folder):
    return [p for p in folder.rglob('*') if p.is_file() and p.name != '.gitkeep']

def boundary_gate():
    if not BOUNDARY_MANIFEST.exists():
        return {}, 'BLOCKED: boundary certification manifest is missing'
    try:
        manifest=json.loads(BOUNDARY_MANIFEST.read_text(encoding='utf-8'))
    except (OSError, json.JSONDecodeError) as exc:
        return {}, f'BLOCKED: boundary certification manifest is unreadable: {exc}'
    versions=manifest.get('boundary_versions', {})
    results={}
    for boundary_id, relative_path in BOUNDARY_FILES.items():
        entry=versions.get(boundary_id, {})
        path=ROOT/relative_path
        checks=entry.get('checks', {})
        required=REQUIRED_BOUNDARY_CHECKS[boundary_id]
        checks_passed=all(checks.get(key) is True for key in required)
        results[boundary_id]={
            'status': entry.get('status', 'NOT_CERTIFIED'),
            'file_present': path.is_file(),
            'checks_passed': checks_passed,
            'geojson': relative_path,
        }
    ready=all(
        item['status']=='CERTIFIED' and item['file_present'] and item['checks_passed']
        for item in results.values()
    )
    return results, ('READY' if ready else 'BLOCKED: certification, checks, or boundary files are incomplete')

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('--preflight',action='store_true',help='Report required inputs and readiness')
    ap.add_argument('--derive-indices',action='store_true',help='Calculate NDVI/NDBI/MNDWI for reflectance GeoTIFFs')
    args=ap.parse_args()
    checks={key:non_placeholder_files(ROOT/'raw'/folder) for key,folder in {
      'landsat_files':'landsat','census2001_files':'census2001',
      'census2011_files':'census2011','tgrac_lulc_files':'tgrac_lulc',
      'ghsl_files':'ghsl','sentinel2_files':'sentinel2',
      'climate_files':'climate','osm_files':'osm','agency_files':'agency',
    }.items()}
    summary={k:len(v) for k,v in checks.items()}
    boundary_status, gate=boundary_gate()
    summary['boundary_versions']=boundary_status
    summary['certified_boundary_geojsons']=sum(
      1 for item in boundary_status.values()
      if item['status']=='CERTIFIED' and item['file_present'] and item['checks_passed']
    )
    summary['boundary_gate']=gate
    summary['data_gate']='READY_FOR_INPUT_QA' if any(summary[k] for k in summary if k.endswith('_files')) else 'NO_SOURCE_DATA_FILES'
    (ROOT/'metadata/analysis_preflight.json').write_text(json.dumps(summary,indent=2),encoding='utf-8')
    print(json.dumps(summary,indent=2))
    if args.derive_indices:
        raise SystemExit('Index derivation is intentionally disabled until band mapping, scale/offset, masks and certified AOI are specified in scene metadata. See docs/ANALYSIS_PROTOCOL.md.')
    print('\nNo empirical analysis was run unless source files are present and validated.')
if __name__=='__main__': main()

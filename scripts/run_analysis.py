#!/usr/bin/env python3
"""Run reproducible descriptive checks and derive Landsat indices where inputs exist.

The script deliberately refuses to run spatial clipping/aggregation until certified
boundary GeoJSONs are placed in raw/boundaries/ and configured below.
"""
from pathlib import Path
import argparse, json, sys
import pandas as pd
ROOT=Path(__file__).resolve().parents[1]

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('--preflight',action='store_true',help='Report required inputs and readiness')
    ap.add_argument('--derive-indices',action='store_true',help='Calculate NDVI/NDBI/MNDWI for reflectance GeoTIFFs')
    args=ap.parse_args()
    checks={
      'landsat_files':list((ROOT/'raw/landsat').rglob('*.tif'))+list((ROOT/'raw/landsat').rglob('*.tiff')),
      'census2001_files':[p for p in (ROOT/'raw/census2001').rglob('*') if p.is_file()],
      'census2011_files':[p for p in (ROOT/'raw/census2011').rglob('*') if p.is_file()],
      'tgrac_lulc_files':[p for p in (ROOT/'raw/tgrac_lulc').rglob('*') if p.is_file()],
      'ghsl_files':[p for p in (ROOT/'raw/ghsl').rglob('*') if p.is_file()],
      'sentinel2_files':[p for p in (ROOT/'raw/sentinel2').rglob('*') if p.is_file()],
      'climate_files':[p for p in (ROOT/'raw/climate').rglob('*') if p.is_file()],
      'osm_files':[p for p in (ROOT/'raw/osm').rglob('*') if p.is_file()],
      'agency_files':[p for p in (ROOT/'raw/agency').rglob('*') if p.is_file()],
    }
    summary={k:len(v) for k,v in checks.items()}
    bounds=list((ROOT/'raw/boundaries').glob('*.geojson')) if (ROOT/'raw/boundaries').exists() else []
    summary['certified_boundary_geojsons']=len(bounds)
    summary['boundary_gate']='READY' if bounds else 'BLOCKED: no certified boundary GeoJSON found'
    summary['data_gate']='READY_FOR_INPUT_QA' if any(summary[k] for k in summary if k.endswith('_files')) else 'NO_SOURCE_DATA_FILES'
    (ROOT/'metadata/analysis_preflight.json').write_text(json.dumps(summary,indent=2),encoding='utf-8')
    print(json.dumps(summary,indent=2))
    if args.derive_indices:
        raise SystemExit('Index derivation is intentionally disabled until band mapping, scale/offset, masks and certified AOI are specified in scene metadata. See docs/ANALYSIS_PROTOCOL.md.')
    print('\nNo empirical analysis was run unless source files are present and validated.')
if __name__=='__main__': main()

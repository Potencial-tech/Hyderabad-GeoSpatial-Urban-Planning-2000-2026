#!/usr/bin/env python3
"""Create immutable-style inventory/checksum manifest for research data release."""
import argparse,hashlib,json,os
from pathlib import Path
EXCLUDE={'.git','.pytest_cache','__pycache__'}
def main():
    p=argparse.ArgumentParser();p.add_argument('--root',default='.');p.add_argument('--output',default='phase1d/data/reports/phase1d_release_manifest.json');a=p.parse_args();root=Path(a.root).resolve();out=Path(a.output).resolve();files=[]
    for f in sorted(root.rglob('*')):
        if not f.is_file() or f.resolve()==out or any(x in EXCLUDE for x in f.parts):continue
        h=hashlib.sha256();
        with f.open('rb') as stream:
            for chunk in iter(lambda:stream.read(1024*1024),b''):h.update(chunk)
        files.append({'path':str(f.relative_to(root)),'size_bytes':f.stat().st_size,'sha256':h.hexdigest()})
    result={'release':'Hyderabad Metropolitan GeoData Engine Phase 1D','file_count':len(files),'files':files,'boundary_certification':'NOT_ASSERTED; see separate Gazette reconciliation and human sign-off records'}
    out.parent.mkdir(parents=True,exist_ok=True);out.write_text(json.dumps(result,indent=2),encoding='utf-8');print(json.dumps({'manifest':str(out),'file_count':len(files)},indent=2))
if __name__=='__main__':main()

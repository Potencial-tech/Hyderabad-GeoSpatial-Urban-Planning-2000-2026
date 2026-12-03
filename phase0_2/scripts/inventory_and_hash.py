import argparse, hashlib, csv
from pathlib import Path
from datetime import datetime, timezone
p=argparse.ArgumentParser(); p.add_argument('--root',default='data/raw'); p.add_argument('--out',default='metadata/file_inventory.csv'); a=p.parse_args()
root=Path(a.root); out=Path(a.out); out.parent.mkdir(parents=True,exist_ok=True)
rows=[]
if root.exists():
 for f in sorted(x for x in root.rglob('*') if x.is_file()):
  h=hashlib.sha256()
  with f.open('rb') as stream:
   for chunk in iter(lambda:stream.read(1024*1024),b''): h.update(chunk)
  rows.append({'relative_path':str(f.relative_to(root)),'bytes':f.stat().st_size,'sha256':h.hexdigest(),'inventory_utc':datetime.now(timezone.utc).isoformat()})
with out.open('w',newline='',encoding='utf-8') as stream:
 w=csv.DictWriter(stream,fieldnames=['relative_path','bytes','sha256','inventory_utc']); w.writeheader(); w.writerows(rows)
print(f'Inventoried {len(rows)} files under {root}; wrote {out}')

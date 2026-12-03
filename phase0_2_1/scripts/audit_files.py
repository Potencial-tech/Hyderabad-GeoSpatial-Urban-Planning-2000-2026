import hashlib, csv
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
out=ROOT/'metadata/file_inventory_sha256.csv'; out.parent.mkdir(parents=True,exist_ok=True)
rows=[]
for p in (ROOT/'raw').rglob('*'):
    if p.is_file():
        h=hashlib.sha256()
        with p.open('rb') as f:
            for chunk in iter(lambda:f.read(1024*1024),b''): h.update(chunk)
        rows.append({'relative_path':str(p.relative_to(ROOT)),'bytes':p.stat().st_size,'sha256':h.hexdigest(),'extension':p.suffix.lower()})
with out.open('w',newline='',encoding='utf-8') as f:
    w=csv.DictWriter(f,fieldnames=['relative_path','bytes','sha256','extension']);w.writeheader();w.writerows(rows)
print(f'Inventoried {len(rows)} files -> {out}')

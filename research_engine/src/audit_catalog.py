#!/usr/bin/env python3
import csv, json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
rows=list(csv.DictReader((ROOT/"config/dataset_catalog.csv").open(encoding="utf-8-sig")))
ids=[r["dataset_id"] for r in rows]
assert len(ids)==len(set(ids)), "duplicate dataset_id"
assert all(r["source_url"].startswith("https://") for r in rows)
assert all(r["status"] for r in rows)
summary={}
for r in rows: summary[r["status"]]=summary.get(r["status"],0)+1
out={"catalogue_rows":len(rows),"unique_ids":len(set(ids)),"status_counts":summary,"audit":"PASS"}
(ROOT/"data/reports/catalogue_audit.json").write_text(json.dumps(out,indent=2),encoding="utf-8")
print(json.dumps(out,indent=2))

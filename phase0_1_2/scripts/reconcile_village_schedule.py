#!/usr/bin/env python3
"""Exact-name schedule-to-polygon reconciliation; ambiguous matches are never auto-accepted."""
import argparse, re, unicodedata
from pathlib import Path
import pandas as pd
import geopandas as gpd

def norm(x):
    if pd.isna(x): return ""
    x=unicodedata.normalize("NFKD",str(x)).encode("ascii","ignore").decode("ascii").lower()
    x=re.sub(r"[^a-z0-9]+"," ",x)
    return " ".join(x.split())

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--schedule",required=True)
    p.add_argument("--geometry",required=True)
    p.add_argument("--outdir",required=True)
    p.add_argument("--district-field",default="DISTRICT_NAME")
    p.add_argument("--mandal-field",default="MANDAL_NAME")
    p.add_argument("--village-field",default="VILLAGE_NAME")
    p.add_argument("--code-field",default="vlgcd11")
    a=p.parse_args()
    out=Path(a.outdir); out.mkdir(parents=True,exist_ok=True)
    s=pd.read_csv(a.schedule,dtype=str).fillna("")
    g=gpd.read_file(a.geometry)
    required=["district_as_published","mandal_as_published","village_as_published"]
    missing=[c for c in required if c not in s.columns]
    if missing: raise SystemExit(f"Schedule missing columns: {missing}")
    for c in ["district_as_published","mandal_as_published","village_as_published"]:
        s[c.replace("_as_published","_normalized")]=s[c].map(norm)
    for c in [a.district_field,a.mandal_field,a.village_field]:
        if c not in g.columns: raise SystemExit(f"Geometry field not found: {c}; fields={list(g.columns)}")
    g["_d"]=g[a.district_field].map(norm); g["_m"]=g[a.mandal_field].map(norm); g["_v"]=g[a.village_field].map(norm)
    if a.code_field in g.columns: g["_code"]=g[a.code_field].astype(str)
    else: g["_code"]=""
    s["_key"]=s["district_normalized"]+"|"+s["mandal_normalized"]+"|"+s["village_normalized"]
    g["_key"]=g["_d"]+"|"+g["_m"]+"|"+g["_v"]
    counts=g.groupby("_key").size().to_dict()
    matched=[]; ambiguous=[]; missing_rows=[]
    for _,row in s.iterrows():
        k=row["_key"]; n=counts.get(k,0)
        if n==1:
            matched.append(row.to_dict())
        elif n>1:
            row=row.copy(); row["candidate_count"]=n; ambiguous.append(row.to_dict())
        else:
            missing_rows.append(row.to_dict())
    pd.DataFrame(matched).to_csv(out/"exact_unique_matches.csv",index=False)
    pd.DataFrame(ambiguous).to_csv(out/"ambiguous_matches_review.csv",index=False)
    pd.DataFrame(missing_rows).to_csv(out/"unmatched_schedule_rows.csv",index=False)
    print("Schedule rows:",len(s))
    print("Geometry features:",len(g))
    print("Exact unique matches:",len(matched))
    print("Ambiguous:",len(ambiguous))
    print("Unmatched:",len(missing_rows))
    print("No fuzzy matches are accepted automatically. Review and document all non-exact rows.")
if __name__=="__main__": main()

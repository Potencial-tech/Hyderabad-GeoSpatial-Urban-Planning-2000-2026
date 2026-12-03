#!/usr/bin/env python3
"""Exact composite-key match of gazette schedule rows to candidate village polygons."""
import argparse, re, unicodedata
from pathlib import Path
import pandas as pd
import geopandas as gpd

def norm(v):
    if pd.isna(v): return ""
    s=unicodedata.normalize("NFKD",str(v)).encode("ascii","ignore").decode("ascii").lower()
    s=re.sub(r"[^a-z0-9]+"," ",s)
    return " ".join(s.split())

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--schedule",required=True); p.add_argument("--geometry",required=True); p.add_argument("--outdir",required=True)
    p.add_argument("--district-field",default="DISTRICT_NAME"); p.add_argument("--mandal-field",default="MANDAL_NAME")
    p.add_argument("--village-field",default="VILLAGE_NAME"); p.add_argument("--code-field",default="vlgcd11")
    a=p.parse_args(); out=Path(a.outdir); out.mkdir(parents=True,exist_ok=True)
    s=pd.read_csv(a.schedule,dtype=str).fillna("")
    g=gpd.read_file(a.geometry)
    need=["district_as_published","mandal_as_published","village_as_published"]
    if any(c not in s for c in need): raise SystemExit(f"Schedule needs columns {need}")
    for src,dst in zip(need,["district_normalized","mandal_normalized","village_normalized"]):
        s[dst]=s[src].map(norm)
    for f in [a.district_field,a.mandal_field,a.village_field]:
        if f not in g: raise SystemExit(f"Missing geometry field {f}; available={list(g.columns)}")
    g["_key"]=g[a.district_field].map(norm)+"|"+g[a.mandal_field].map(norm)+"|"+g[a.village_field].map(norm)
    s["_key"]=s.district_normalized+"|"+s.mandal_normalized+"|"+s.village_normalized
    counts=g.groupby("_key").size().to_dict()
    unique=[]; ambiguous=[]; unmatched=[]
    for _,row in s.iterrows():
        n=counts.get(row["_key"],0)
        d=row.to_dict()
        if n==1:
            unique.append(d)
        elif n>1:
            d["candidate_count"]=n; ambiguous.append(d)
        else: unmatched.append(d)
    pd.DataFrame(unique).to_csv(out/"exact_unique_matches.csv",index=False)
    pd.DataFrame(ambiguous).to_csv(out/"ambiguous_matches.csv",index=False)
    pd.DataFrame(unmatched).to_csv(out/"unmatched_schedule_rows.csv",index=False)
    print(f"Schedule={len(s)}; geometry={len(g)}; unique={len(unique)}; ambiguous={len(ambiguous)}; unmatched={len(unmatched)}")
    print("Exact unique matches are candidates only. Confirm codes and legal schedule manually.")
if __name__=="__main__": main()

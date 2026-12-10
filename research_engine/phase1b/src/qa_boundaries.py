#!/usr/bin/env python3
import argparse,json
from pathlib import Path
import geopandas as gpd
ROOT=Path(__file__).resolve().parents[2]
def stats(path):
    g=gpd.read_file(path)
    if g.crs is None: raise ValueError(f"CRS missing: {path}")
    projected=g.to_crs(32644)
    return {"file":str(path),"features":len(g),"crs":str(g.crs),"geom_types":sorted(g.geom_type.unique().tolist()),
      "null":int(g.geometry.isna().sum()),"empty":int(g.geometry.is_empty.sum()),"invalid":int((~g.geometry.is_valid).sum()),
      "area_km2":float(projected.area.sum()/1e6),"bounds":g.total_bounds.tolist()}
def main():
    p=argparse.ArgumentParser(); p.add_argument("files",nargs="+"); a=p.parse_args()
    result=[stats(Path(x)) for x in a.files]
    out=ROOT/"phase1b/data/reports/boundary_geometry_qa.json"; out.parent.mkdir(parents=True,exist_ok=True)
    out.write_text(json.dumps(result,indent=2),encoding="utf-8"); print(json.dumps(result,indent=2))
if __name__=="__main__":main()

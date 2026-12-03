import argparse,json
from pathlib import Path
import geopandas as gpd
p=argparse.ArgumentParser();p.add_argument('--input',required=True);p.add_argument('--out',default='vector_qa.json');a=p.parse_args()
gdf=gpd.read_file(a.input)
geom=gdf.geometry
result={'file':str(Path(a.input).resolve()),'feature_count':int(len(gdf)),'crs':str(gdf.crs),'columns':list(gdf.columns),'null_count_by_column':{c:int(gdf[c].isna().sum()) for c in gdf.columns},'empty_geometry_count':int(geom.is_empty.sum()) if geom is not None else None,'invalid_geometry_count':int((~geom.is_valid).sum()) if geom is not None else None,'geometry_types':{str(k):int(v) for k,v in geom.geom_type.value_counts(dropna=False).items()} if geom is not None else {},'bounds_native':list(gdf.total_bounds) if len(gdf) else None,'duplicate_full_rows':int(gdf.duplicated().sum())}
Path(a.out).write_text(json.dumps(result,indent=2),encoding='utf-8');print(json.dumps(result,indent=2))

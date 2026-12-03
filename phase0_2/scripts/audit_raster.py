import argparse,json
from pathlib import Path
import rasterio
from rasterio.warp import transform_bounds
p=argparse.ArgumentParser();p.add_argument('--input',required=True);p.add_argument('--out',default='raster_qa.json');a=p.parse_args()
with rasterio.open(a.input) as ds:
 bounds=list(ds.bounds)
 try: wgs84=list(transform_bounds(ds.crs, 'EPSG:4326', *ds.bounds)) if ds.crs else None
 except Exception: wgs84=None
 result={'file':str(Path(a.input).resolve()),'driver':ds.driver,'crs':str(ds.crs),'width':ds.width,'height':ds.height,'band_count':ds.count,'dtype':list(ds.dtypes),'nodata':ds.nodata,'bounds_native':bounds,'bounds_epsg4326':wgs84,'pixel_size':list(ds.res),'is_tiled':ds.is_tiled,'valid_data_fraction_by_band':[]}
 for i in range(1,ds.count+1):
  mask=ds.read_masks(i); result['valid_data_fraction_by_band'].append(float((mask>0).sum()/mask.size))
 Path(a.out).write_text(json.dumps(result,indent=2),encoding='utf-8'); print(json.dumps(result,indent=2))

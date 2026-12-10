#!/usr/bin/env python3
"""Render reproducible quicklook maps for manifest rasters marked ready."""
import argparse,csv,re
from pathlib import Path
import numpy as np
import rasterio
from rasterio.enums import Resampling
import matplotlib.pyplot as plt

def main():
    p=argparse.ArgumentParser();p.add_argument('--manifest',required=True);p.add_argument('--out',required=True);p.add_argument('--max-dimension',type=int,default=1800);a=p.parse_args()
    rows=list(csv.DictReader(open(a.manifest,newline='',encoding='utf-8-sig')));out=Path(a.out);out.mkdir(parents=True,exist_ok=True);done=[]
    for r in rows:
        if r.get('status','').lower() not in ('ready','approved_for_analysis'):continue
        fp=Path(r['filename']);fp=fp if fp.is_absolute() else Path(a.manifest).resolve().parents[1]/fp
        if not fp.exists():raise SystemExit(f'Missing raster: {fp}')
        with rasterio.open(fp) as ds:
            band=int(r.get('band') or 1)
            if band<1 or band>ds.count:band=1
            scale=min(1,a.max_dimension/max(ds.width,ds.height));h=max(1,int(ds.height*scale));w=max(1,int(ds.width*scale))
            arr=ds.read(band,out_shape=(h,w),resampling=Resampling.nearest if 'label' in r.get('variable','') else Resampling.average,masked=True)
            fig,ax=plt.subplots(figsize=(9,8));im=ax.imshow(arr,cmap='viridis');ax.set_axis_off()
            ax.set_title(f"{r['product']} | {r['epoch']} | {r['temporal_status']}\n{r['layer_id']}")
            fig.colorbar(im,ax=ax,shrink=.72,label=r.get('variable','value'));fig.tight_layout()
            name=re.sub(r'[^A-Za-z0-9_-]+','_',r['layer_id'])+'.png';dest=out/name;fig.savefig(dest,dpi=180,bbox_inches='tight');plt.close(fig)
            done.append({'layer_id':r['layer_id'],'map':str(dest),'crs':str(ds.crs),'shape':[ds.height,ds.width]})
    print(f'Rendered {len(done)} epoch maps')
    if done:
        import json;(out/'map_index.json').write_text(json.dumps(done,indent=2),encoding='utf-8')
    else: print('No maps rendered: no raster manifest records are ready.')
if __name__=='__main__':main()

#!/usr/bin/env python3
"""Create a fully specified Phase 1E raster manifest; does not claim files exist."""
import csv
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'config' / 'raster_manifest.csv'
FIELDS = ['layer_id','product','product_version','epoch','temporal_status','variable','filename','source_url','source_citation','crs','pixel_size_m','nodata','confidence_threshold','boundary_frame','boundary_release_id','license','sha256','processing_notes','status','band']
rows=[]

def add(layer_id, product, version, epoch, temporal, variable, filename, url, citation, pixel, license_, notes, band='1', status='pending_boundary_and_export'):
    rows.append({'layer_id':layer_id,'product':product,'product_version':version,'epoch':epoch,'temporal_status':temporal,'variable':variable,'filename':filename,'source_url':url,'source_citation':citation,'crs':'EPSG:32644','pixel_size_m':pixel,'nodata':'source_defined','confidence_threshold':'','boundary_frame':'hmda2008','boundary_release_id':'','license':license_,'sha256':'','processing_notes':notes,'status':status,'band':band})

built_url='https://developers.google.com/earth-engine/datasets/catalog/JRC_GHSL_P2023A_GHS_BUILT_S'
pop_url='https://developers.google.com/earth-engine/datasets/catalog/JRC_GHSL_P2023A_GHS_POP'
for y in [2000,2005,2010,2015,2020,2025]:
    temporal='modelled_historical_estimate' if y<=2020 else 'model_projection'
    add(f'HYD-GHSL-BS-{y}','GHSL-BUILT-S','P2023A',y,temporal,'built_surface_m2',f'data/inputs/ghsl_built_surface_{y}_hmda2008.tif',built_url,'Pesaresi & Politis (2023), DOI 10.2905/9F06F36F-4B11-47EC-ABB0-4F8B7B1D72EA',100,'European Commission reuse with attribution','built_surface band; m² per 100 m cell; 2025 is projection')
    add(f'HYD-GHSL-POP-{y}','GHSL-POP','P2023A',y,temporal,'population_count',f'data/inputs/ghsl_population_{y}_hmda2008.tif',pop_url,'Schiavina et al. (2023), DOI 10.2905/2FF68A52-5B5B-4A22-8F40-C41DA8332CFE',100,'European Commission reuse with attribution','population_count band; cell population; 2025 is projection')

dw_url='https://developers.google.com/earth-engine/datasets/catalog/GOOGLE_DYNAMICWORLD_V1'
classes='water, trees, grass, flooded_vegetation, crops, shrub_and_scrub, built, bare, snow_and_ice'
for y in list(range(2016,2026))+[2026]:
    temporal='annual_seasonal_composite_july_october' if y<=2025 else 'partial_year_ytd_through_2026_12_09'
    add(f'HYD-DW-{y}','DYNAMIC-WORLD','V1',y,temporal,'landcover_probabilities_and_labels',f'data/inputs/dynamic_world_{y}_' + ('ytd' if y==2026 else 'july_october') + '_hmda2008.tif',dw_url,'Brown et al. (2022), Dynamic World V1; DOI 10.1038/s41597-022-01307-4',10,'CC BY 4.0',f'Bands: {classes}; label_from_mean_probabilities; top_probability; label_conf_50/60/70. 2026 is partial YTD, exclude from annual trend comparisons',band='all')

landsat_url='https://www.usgs.gov/landsat-missions/landsat-collection-2-level-2-science-products'
for y in [2000,2005,2010,2015,2020,2025,2026]:
    temporal='calendar_year_median_surface_reflectance' if y<=2025 else 'partial_year_ytd_through_2026_12_09'
    add(f'HYD-LS-{y}','LANDSAT-C2-L2','T1_L2',y,temporal,'surface_reflectance_and_indices',f'data/inputs/landsat_sr_composite_{y}_hmda2008.tif',landsat_url,'USGS Landsat Collection 2 Level-2; cite sensor-specific product IDs in final manuscript',30,'USGS public domain','Harmonised blue/green/red/nir/swir1/swir2, NDVI, NDBI, scene_count; 2026 is partial YTD; sensor harmonisation and SLC-off caveats apply',band='all')

OUT.parent.mkdir(parents=True,exist_ok=True)
with OUT.open('w',newline='',encoding='utf-8') as f:
    w=csv.DictWriter(f,fieldnames=FIELDS); w.writeheader(); w.writerows(rows)
print(f'Wrote {len(rows)} planned raster records to {OUT}; all remain pending until boundary approval and actual exports.')

from pathlib import Path
import argparse, json, os
import geopandas as gpd
from sqlalchemy import create_engine, text

def main(directory):
    url=os.environ.get('DATABASE_URL')
    if not url: raise SystemExit('Set DATABASE_URL; no database credentials are embedded in code.')
    engine=create_engine(url)
    with engine.begin() as con:
        con.execute(text('CREATE EXTENSION IF NOT EXISTS postgis'))
        con.execute(text('CREATE SCHEMA IF NOT EXISTS hmr'))
    files=sorted(Path(directory).glob('*.parquet')) + sorted(Path(directory).glob('*.gpkg'))
    if not files: raise SystemExit(f'No GeoParquet files found in {directory}')
    for path in files:
        gdf=gpd.read_parquet(path) if path.suffix == '.parquet' else gpd.read_file(path)
        if gdf.crs is None: raise ValueError(f'{path}: CRS metadata missing')
        # Registry is upserted before features. The raw source lineage stays on each feature.
        first=gdf.iloc[0]
        with engine.begin() as con:
            con.execute(text('''INSERT INTO hmr.layer_registry(layer_id,display_name,source_id,source_url,source_vintage,license,source_crs,status,notes)
            VALUES(:lid,:name,:sid,:url,:vintage,:lic,:crs,'standardized','Loaded from Phase 1C GeoParquet')
            ON CONFLICT(layer_id) DO UPDATE SET status='standardized', updated_at=now()'''),
            {'lid':str(first.layer_id),'name':str(first.layer_id),'sid':str(first.source_id),'url':str(first.source_url),'vintage':str(first.source_vintage),'lic':str(first.license),'crs':str(first.source_crs)})
        gdf=gdf.to_crs('EPSG:4326')
        gdf['geom_utm44']=gdf.to_crs('EPSG:32644').geometry
        gdf=gdf.rename_geometry('geom')
        keep=['feature_uid','layer_id','source_id','source_url','source_vintage','license','source_crs','analysis_crs','ingested_at_utc','source_feature_key','source_attributes_json','geom','geom_utm44']
        staging='stg_'+''.join(ch if ch.isalnum() else '_' for ch in str(first.layer_id).lower())
        gdf[keep].to_postgis(staging,engine,schema='hmr',if_exists='replace',index=False)
        with engine.begin() as con:
            con.execute(text(f'''INSERT INTO hmr.feature_store ({','.join(keep)})
              SELECT {','.join(keep)} FROM hmr.{staging}
              ON CONFLICT(feature_uid) DO UPDATE SET
                layer_id=EXCLUDED.layer_id, source_id=EXCLUDED.source_id,
                source_url=EXCLUDED.source_url, source_vintage=EXCLUDED.source_vintage,
                license=EXCLUDED.license, source_crs=EXCLUDED.source_crs,
                analysis_crs=EXCLUDED.analysis_crs, ingested_at_utc=EXCLUDED.ingested_at_utc,
                source_feature_key=EXCLUDED.source_feature_key,
                source_attributes_json=EXCLUDED.source_attributes_json,
                geom=EXCLUDED.geom, geom_utm44=EXCLUDED.geom_utm44'''))
            con.execute(text(f'DROP TABLE hmr.{staging}'))
        print(json.dumps({'layer_id':str(first.layer_id),'loaded_features':len(gdf)}))
if __name__=='__main__':
    p=argparse.ArgumentParser(); p.add_argument('--directory',default='phase1c/data/standardized'); a=p.parse_args(); main(a.directory)

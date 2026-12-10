"""Apache Sedona starter. Run inside a Spark/Sedona environment with GeoParquet support."""
import argparse, os
from pyspark.sql import SparkSession
from sedona.spark import *
from sedona.sql import st_functions as ST

def main(points_path, polygon_path, output_path, boundary_certified=False):
    if not boundary_certified:
        raise SystemExit('Boundary frame is not certified. Complete Phase 1B legal schedule and QA gates first.')
    spark=(SparkSession.builder.appName('HMR-Phase1C-Sedona')
           .config('spark.sql.extensions','org.apache.sedona.sql.SedonaSqlExtensions')
           .config('spark.serializer','org.apache.spark.serializer.KryoSerializer')
           .getOrCreate())
    points=spark.read.parquet(points_path); polygons=spark.read.parquet(polygon_path)
    # GeoPandas GeoParquet stores WKB in the geometry column; decode explicitly.
    points.selectExpr('*', 'ST_GeomFromWKB(geometry) AS geom').createOrReplaceTempView('points')
    polygons.selectExpr('*', 'ST_GeomFromWKB(geometry) AS geom').createOrReplaceTempView('polygons')
    joined=spark.sql('''SELECT p.feature_uid AS point_uid, a.feature_uid AS polygon_uid,
      a.layer_id AS polygon_layer, ST_AsText(ST_Transform(p.geom, 'EPSG:4326', 'EPSG:32644')) AS point_wkt
      FROM points p JOIN polygons a ON ST_Intersects(p.geom, a.geom)''')
    joined.write.mode('overwrite').parquet(output_path)
    spark.stop()
if __name__=='__main__':
    ap=argparse.ArgumentParser(); ap.add_argument('--points',required=True); ap.add_argument('--polygons',required=True); ap.add_argument('--output',required=True); ap.add_argument('--boundary-certified',action='store_true'); x=ap.parse_args(); main(x.points,x.polygons,x.output,x.boundary_certified)

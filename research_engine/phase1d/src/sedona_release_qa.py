#!/usr/bin/env python3
"""Apache Sedona QA starter: overlay counts and invalid-geometry diagnostics."""
import argparse
from pyspark.sql import SparkSession
from sedona.spark import *
from sedona.spark import SedonaContext

def main():
    p=argparse.ArgumentParser();p.add_argument('--wards',required=True,help='Ward GeoParquet path');p.add_argument('--admin',required=True,help='Selected administrative frame GeoParquet path');p.add_argument('--output',default='phase1d/data/reports/sedona_overlay_qa');a=p.parse_args()
    spark=SedonaContext.create(SparkSession.builder.appName('Hyderabad-Phase1D-QA').getOrCreate())
    wards=spark.read.parquet(a.wards);admin=spark.read.parquet(a.admin)
    wards.createOrReplaceTempView('wards');admin.createOrReplaceTempView('admin')
    result=spark.sql('''SELECT COUNT(*) AS intersecting_pairs, COUNT(DISTINCT w.feature_uid) AS wards_intersecting_admin FROM wards w JOIN admin a ON ST_Intersects(w.geometry,a.geometry)''')
    result.show(truncate=False)
    invalid=spark.sql('''SELECT COUNT(*) AS invalid_or_empty FROM wards WHERE geometry IS NULL OR ST_IsEmpty(geometry) OR NOT ST_IsValid(geometry)''')
    invalid.show(truncate=False)
    result.coalesce(1).write.mode('overwrite').json(a.output)
    spark.stop()
if __name__=='__main__':main()

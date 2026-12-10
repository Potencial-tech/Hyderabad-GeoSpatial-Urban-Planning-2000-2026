-- Run in DuckDB with spatial extension and a selected Overture release.
-- Replace RELEASE and the bounding box only after official HMR polygon validation.
INSTALL spatial; LOAD spatial;
INSTALL httpfs; LOAD httpfs;
SET s3_region='us-west-2';
-- Example bbox is only a rough discovery window, NOT an analysis boundary.
-- Replace it with a geometry-derived envelope from the approved HMR polygon.
CREATE OR REPLACE TABLE hyd_buildings AS
SELECT * FROM read_parquet(
  's3://overturemaps-us-west-2/release/RELEASE/theme=buildings/type=building/*',
  hive_partitioning=true
)
WHERE bbox.xmin <= 78.90 AND bbox.xmax >= 78.00
  AND bbox.ymin <= 17.80 AND bbox.ymax >= 17.10;
COPY hyd_buildings TO 'data/raw/other/overture_buildings_hyd.parquet' (FORMAT PARQUET);
-- Repeat using theme=transportation/type=segment for road network.
-- Use a geometry clip against official polygon after retrieval; do not use this bbox
-- as the final study boundary.

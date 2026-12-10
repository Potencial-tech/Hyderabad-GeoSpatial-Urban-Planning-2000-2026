CREATE SCHEMA IF NOT EXISTS research;
CREATE TABLE IF NOT EXISTS research.phase1e_zonal_baseline (
  layer_id text NOT NULL, product text NOT NULL, product_version text NOT NULL,
  epoch integer NOT NULL, temporal_status text NOT NULL, variable text NOT NULL,
  zone_id text NOT NULL, boundary_frame text NOT NULL, boundary_release_id text NOT NULL,
  zone_area_km2 double precision, valid_pixel_count bigint,
  valid_pixel_coverage_pct double precision, raster_sum double precision,
  raster_mean double precision, built_up_km2 double precision,
  built_up_fraction_pct double precision, population_estimate double precision,
  population_density_per_km2 double precision, qa_status text NOT NULL,
  created_at timestamptz NOT NULL DEFAULT now(),
  PRIMARY KEY(layer_id, zone_id, boundary_release_id)
);
CREATE INDEX IF NOT EXISTS phase1e_zonal_frame_epoch_idx ON research.phase1e_zonal_baseline(boundary_frame, epoch);

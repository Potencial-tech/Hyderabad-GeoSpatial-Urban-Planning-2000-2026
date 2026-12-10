CREATE EXTENSION IF NOT EXISTS postgis;
CREATE SCHEMA IF NOT EXISTS hmr;
CREATE TABLE IF NOT EXISTS hmr.layer_registry (
  layer_id text PRIMARY KEY, display_name text NOT NULL, source_id text NOT NULL,
  source_url text NOT NULL, source_vintage text NOT NULL, license text NOT NULL,
  source_crs text, analysis_crs text NOT NULL DEFAULT 'EPSG:32644',
  status text NOT NULL CHECK (status IN ('pending','standardized','qa_passed','certified','rejected')),
  notes text, updated_at timestamptz NOT NULL DEFAULT now()
);
CREATE TABLE IF NOT EXISTS hmr.feature_store (
  feature_uid text PRIMARY KEY, layer_id text NOT NULL REFERENCES hmr.layer_registry(layer_id),
  source_id text NOT NULL, source_url text NOT NULL, source_vintage text NOT NULL,
  license text NOT NULL, source_crs text NOT NULL, analysis_crs text NOT NULL,
  ingested_at_utc timestamptz NOT NULL, source_feature_key text,
  source_attributes_json jsonb NOT NULL DEFAULT '{}'::jsonb,
  geom geometry(Geometry,4326) NOT NULL,
  geom_utm44 geometry(Geometry,32644)
);
CREATE INDEX IF NOT EXISTS feature_store_geom_gix ON hmr.feature_store USING GIST (geom);
CREATE INDEX IF NOT EXISTS feature_store_geom_utm44_gix ON hmr.feature_store USING GIST (geom_utm44);
CREATE INDEX IF NOT EXISTS feature_store_layer_idx ON hmr.feature_store(layer_id);
CREATE TABLE IF NOT EXISTS hmr.boundary_registry (
  frame_id text PRIMARY KEY, legal_reference text NOT NULL, geometry_path text,
  certified boolean NOT NULL DEFAULT false, certification_date date,
  qa_report text, notes text NOT NULL
);
-- Explicitly prevent unverified legal boundaries from entering the feature store as certified frames.
CREATE TABLE IF NOT EXISTS hmr.boundary_certification_events (
  event_id bigserial PRIMARY KEY, frame_id text NOT NULL REFERENCES hmr.boundary_registry(frame_id),
  event_time timestamptz NOT NULL DEFAULT now(), actor text NOT NULL,
  evidence text NOT NULL, passed boolean NOT NULL
);

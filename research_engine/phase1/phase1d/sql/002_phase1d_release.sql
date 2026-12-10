-- Apply after phase1c/sql/001_schema.sql. PostGIS extension required.
CREATE SCHEMA IF NOT EXISTS research_release;
CREATE TABLE IF NOT EXISTS research_release.boundary_release_registry (
  frame_id text PRIMARY KEY,
  legal_reference text NOT NULL,
  source_schedule_sha256 text,
  source_geometry_sha256 text,
  geometry_path text,
  qa_report_path text,
  human_signoff_path text,
  release_status text NOT NULL DEFAULT 'PENDING',
  reviewer text,
  review_date date,
  notes text,
  CHECK (release_status IN ('PENDING','MATCHED_PENDING_QA','QA_PASS_PENDING_SIGNOFF','APPROVED_FOR_RESEARCH','REJECTED'))
);
CREATE TABLE IF NOT EXISTS research_release.layer_release_registry (
  layer_id text PRIMARY KEY,
  source_name text NOT NULL,
  source_url text,
  source_vintage text,
  licence text,
  source_sha256 char(64),
  output_path text,
  output_sha256 char(64),
  crs text,
  feature_count bigint,
  qa_status text NOT NULL DEFAULT 'PENDING',
  release_notes text,
  CHECK (qa_status IN ('PENDING','PASS','REVIEW_REQUIRED','REJECTED'))
);
CREATE INDEX IF NOT EXISTS boundary_release_status_idx ON research_release.boundary_release_registry(release_status);
CREATE INDEX IF NOT EXISTS layer_release_status_idx ON research_release.layer_release_registry(qa_status);

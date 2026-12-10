# Phase 1C — Geospatial data model, harmonisation and spatial database integration

Phase 1C provides the reproducible integration layer between Phase 1 source acquisition and later empirical analysis. It does **not** certify the HMDA 2008 or HMR 2025 boundaries; it enforces Phase 1B's fail-closed legal-boundary gates.

## Deliverables
- Canonical layer manifest and data dictionary.
- GeoPandas harmonisation pipeline: CRS normalisation, stable feature keys, source lineage, geometry QA, GeoParquet outputs.
- PostGIS schema, Docker Compose service and optional loader.
- Apache Sedona Spark SQL starter for spatial overlays and area summaries.
- Automated tests using synthetic geometries only (not Hyderabad observations).

## Quick start
```bash
python -m pip install -r requirements-phase1c.txt
python phase1c/src/validate_manifest.py
python phase1c/src/harmonize_layers.py --manifest phase1c/config/layer_manifest.csv
```

Set `input_path` in the manifest to an acquired local file. Rows with blank paths are intentionally pending and are skipped. By default, invalid geometries fail the layer; use `--repair-invalid` only after recording the repair decision in the lineage notes. Outputs are written to `phase1c/data/standardized/` as GeoParquet plus a JSON QA report.

### PostGIS
```bash
docker compose -f phase1c/docker-compose.yml up -d
# set DATABASE_URL, then load the standardized layers:
python phase1c/src/load_postgis.py --directory phase1c/data/standardized
```

### Sedona
Use `phase1c/src/sedona_overlay.py` in a Spark + Apache Sedona environment. It reads the standardised GeoParquet layers and runs sample intersection/area summaries. It refuses to label boundary outputs as authoritative unless the boundary certification flag is explicitly set in the boundary registry.

## Boundary gate
`phase1b` legal schedule matching and QA remain authoritative. Populate the 2008 and 2025 Gazette schedules, download the relevant administrative polygons, reconcile village codes/names, build the scheduled unions, and pass all Phase 1B QA checks before setting `certified=true` in `phase1c/config/boundary_registry.csv`. Do not promote the TGRAC HMDA candidate solely because its layer name says HMDA.

## Coordinate reference systems
- Exchange / source preservation: EPSG:4326.
- Hyderabad metric analysis: EPSG:32644 (WGS 84 / UTM zone 44N), subject to source CRS verification.
- Area outputs are computed after projection to EPSG:32644 and reported in km². Never calculate area directly in geographic degrees.

## Reproducibility and data governance
Every feature receives a deterministic `feature_uid` based on source ID, layer ID and source feature key (or source row index fallback). Original attributes are preserved in `source_attributes_json`; source URL, licence, vintage and ingestion timestamp travel with each feature. Raw source files are never overwritten. GeoParquet files are analytical derivatives, not substitutes for original data.

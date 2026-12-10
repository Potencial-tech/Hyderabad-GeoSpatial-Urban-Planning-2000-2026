# Hyderabad GeoData Acquisition Engine — Phase 1

This repository package contains Phase 1 source discovery/catalogue and Phase 1B legal boundary acquisition engineering.

- Phase 1: `docs/ACQUISITION_GUIDE.md`
- Phase 1B: `phase1b/docs/PHASE1B_BOUNDARY_ACQUISITION.md`
- Phase 1B completion report: `phase1b/data/reports/PHASE1B_COMPLETION_REPORT.md`

**Important:** Phase 1B scripts and source discovery are delivered, but final official boundary geometry certification remains pending download and complete Gazette schedule reconciliation on an internet-enabled machine.
- Phase 1C: `phase1c/README.md`
- Phase 1C completion report: `phase1c/data/reports/PHASE1C_COMPLETION_REPORT.md`

Phase 1C adds a canonical data model, harmonisation and QA pipeline, PostGIS schema/loader, and Apache Sedona starter. It standardises the one previously acquired Metro Stations layer. The legal boundary polygons and remaining source layers are still pending; see the Phase 1C report before interpreting the package as a completed citywide data build.

## Phase 1E — Empirical Spatial Baseline

Phase 1E adds the reproducible raster-analysis framework for built-up surface, land-cover and population baselines. See `phase1e/README.md`. It does not claim empirical Hyderabad results until Phase 1D boundaries are approved and the documented source rasters are acquired, validated and processed.

## Phase 1E execution status (10 Dec 2026)

Phase 1E scripts and manifest are prepared and locally validated. The execution report is `phase1e/data/reports/PHASE1E_EXECUTION_STATUS_2026-12-10.md`. The eight ArcGIS boundary download attempts were blocked by runtime DNS resolution; legal schedules and human sign-off remain incomplete; Earth Engine exports require the user's authenticated Code Editor session and an approved asset. No empirical rasters, maps or zonal statistics have been fabricated. See `phase1e/gee/README.md` for the exact export sequence and `phase1e/src/run_analysis_pipeline.py` for post-export processing.

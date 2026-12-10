# Phase 1E — Empirical Spatial Baseline and Urban Change Analysis (2000–2026)

Phase 1E contains the post-boundary analytical pipeline and Earth Engine export scripts. **No Hyderabad-wide empirical outputs are released until the approved boundary, actual raster files and integrity checks are present.** The live execution status is documented in `data/reports/PHASE1E_EXECUTION_STATUS_2026-12-10.md`.

## Research geography

- `hmda2008`: fixed longitudinal comparison frame, subject to Phase 1D legal approval.
- `hmr2025`: expanded current planning frame, reported separately.
- `ghmc`: urban core/ward analysis, with ward vintage explicitly recorded.

Never compare raw area totals from different boundary frames as if they describe temporal growth.

## Data tracks and temporal interpretation

1. **GHSL built-up surface and population:** 2000, 2005, 2010, 2015 and 2020 historical modelled estimates; 2025 is a model projection. There is no 2026 GHSL epoch.
2. **Landsat Collection 2 Level-2:** calendar-year surface-reflectance median composites for 2000, 2005, 2010, 2015, 2020 and 2025, plus partial 2026 YTD. These are input features, not a validated built-up classification. Sensor harmonisation, QA_PIXEL/QA_RADSAT masking, scale factors and Landsat 7 SLC-off gaps must be documented.
3. **Dynamic World V1:** July–October seasonal probability composites for 2016–2025; confidence-masked class labels at 0.50, 0.60 and 0.70. 2026 is a partial YTD window through 2026-12-09, not a full-year observation.
4. **Population sensitivity:** GHSL-POP historical estimates and optional WorldPop annual estimates must remain separate product families unless cross-product comparison is performed.
5. **Urban form:** built-up density, edge/patch metrics and zonal distributions require a consistent projected grid and approved zone polygons.

## Setup

```bash
pip install -r phase1e/requirements-phase1e.txt
```

## Earth Engine export sequence

See `gee/README.md`. The three scripts are:

- `gee/export_ghsl_baseline.js`
- `gee/export_landsat_composites.js`
- `gee/export_dynamic_world.js`

They require an approved Phase 1D Earth Engine asset with `boundary_status=approved_for_research` and a single consistent `boundary_release_id`. No provisional rectangle is permitted.

## Raster manifest

`config/raster_manifest.csv` contains 30 planned product/epoch records. They remain pending until exports are downloaded and verified. Populate the `boundary_release_id` and actual `sha256`, verify CRS, resolution, band names and provenance, then set `status=ready`. Never set a row ready before the file exists and its checksum is computed.

```bash
python phase1e/src/verify_raster_manifest.py \
  --manifest phase1e/config/raster_manifest.csv
```

## Post-export analysis

Provide a GeoPackage containing approved polygon zones and the fields:

- `zone_id` — unique and non-null;
- `boundary_status` — exactly `approved_for_research` for every feature;
- `boundary_release_id` — one consistent release ID matching the raster manifest.

Then run the ordered pipeline:

```bash
python phase1e/src/run_analysis_pipeline.py \
  --manifest phase1e/config/raster_manifest.csv \
  --zones phase1d/data/processed/hmda2008_selected_villages.gpkg \
  --out phase1e/data/processed \
  --maps phase1e/data/maps
```

The pipeline performs checksum/metadata validation, zonal GHSL summaries, Dynamic World class-share and confidence sensitivity, GHSL built-up threshold sensitivity, and epoch quicklook map rendering. It fails closed if no rasters are ready or the boundary release does not match.

## Interpretation rules

- GHSL 2025 is a projection, not an observed 2025 built-up measurement.
- Dynamic World is a per-image model prediction; preserve probabilities and disclose threshold sensitivity.
- The July–October Dynamic World window is a seasonal composite, not a full-year composite.
- Dynamic World 2026 and Landsat 2026 are partial YTD only and must not enter full-year trend comparisons.
- A raster's nominal pixel size is not positional accuracy or thematic accuracy.
- Population grids are estimates, not census counts.
- Use fixed HMDA 2008 geography for longitudinal change; report HMR 2025 as a separate contemporary planning frame.

## Tests

```bash
pytest -q phase1b/tests phase1c/tests phase1d/tests phase1e/tests
```

# Earth Engine execution instructions

## Prerequisites

1. Complete Phase 1D legal schedule reconciliation, geometry QA and human sign-off.
2. Upload the approved HMDA 2008 polygon GeoPackage/Shapefile to the user's Earth Engine Assets.
3. Every feature must carry `boundary_status=approved_for_research` and the same `boundary_release_id`.
4. Replace `REPLACE_WITH_APPROVED_HMDA2008_ASSET_ID` and `REPLACE_WITH_PHASE1D_RELEASE_ID` in each script.
5. Sign in to the Earth Engine Code Editor using the research account.

## Run order

1. `export_ghsl_baseline.js` — exports GHSL built-up surface and population for 2000, 2005, 2010, 2015, 2020 and 2025. The 2025 layer is a model projection, not a direct observation.
2. `export_landsat_composites.js` — exports calendar-year Landsat Collection 2 Level-2 surface-reflectance medians for 2000, 2005, 2010, 2015, 2020 and 2025, plus a partial 2026 YTD composite. The composite is a feature archive, not a built-up classification.
3. `export_dynamic_world.js` — exports July–October annual probability composites and confidence-masked labels for 2016–2025; 2026 is a partial YTD period through 2026-12-09. Confidence thresholds are 0.50, 0.60 and 0.70.
4. Start the generated tasks in the Tasks panel and wait for successful completion.
5. Download GeoTIFFs from Google Drive to `phase1e/data/inputs/` using the filenames in `config/raster_manifest.csv`.
6. Populate `boundary_release_id`, `sha256`, and set `status=ready` only after confirming the file, CRS, pixel size, band names and provenance.

## Separate geography runs

The primary longitudinal frame is `hmda2008`, held constant for all historical comparisons. If a 2025 HMR-wide analysis is required, run a separate export with the approved HMR asset and `frameName='hmr2025'`. Never combine raw area totals from the two frames as if they shared a fixed boundary.

## Export caveats

- GHSL epochs through 2020 are modelled historical estimates; 2025 is a projection. There is no 2026 GHSL epoch in this product.
- Dynamic World starts in June 2015. The July–October window is a fixed seasonal comparison window; it is not a full-year composite.
- Dynamic World 2026 is partial year-to-date and must not enter full-year trend calculations.
- Landsat 2026 is partial year-to-date. Landsat sensor transitions and Landsat 7 SLC-off gaps require explicit reporting.
- The Landsat NDVI/NDBI bands are explanatory features, not a validated land-use classification.

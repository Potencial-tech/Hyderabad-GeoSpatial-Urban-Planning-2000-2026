# Phase 1E execution status — 10 December 2026

## Executive result

The Phase 1E processing framework has been expanded and locally validated, but the requested empirical sequence could not be completed end-to-end in this execution environment. No legal boundary polygon was acquired or approved, Earth Engine exports were not run, no actual Phase 1E rasters are present, and therefore no Hyderabad epoch maps, zonal statistics or empirical sensitivity results are reported.

This is an evidence-based blocked execution, not a completed empirical baseline. No synthetic data or approximate boundaries were substituted.

## 1. Official boundary acquisition and approval

### Sources identified

- HMDA official website confirms the 2008 HMDA jurisdiction was constituted by G.O.Ms.No.570 dated 25-08-2008 and reports 7,257 km²; it also confirms the 2025 HMR extension under G.O.Ms.No.68 dated 12-03-2025, reporting 1,355 villages, 104 mandals, 11 districts and 10,472.723 km².
- TGRAC GWP Village_Boundary layer is documented as a polygon feature layer in EPSG:4326 with maximum record count 1,000. This is an administrative source candidate, not proof of the Gazette boundary.
- GHMC/TGRAC candidate services remain source/vintage candidates and require reconciliation.

### Acquisition attempt

The Phase 1D ArcGIS downloader was executed against eight configured layers:
`tgrac_village_gwp`, `tgrac_mandal_gwp`, `tgiic_village`, `tcur_hmda_candidate`, `tcur_ghmc_candidate`, `tcur_wards_candidate`, `ghmc_municipal_candidate`, `ghmc_wards_candidate`.

Result: 0/8 downloaded. All requests failed at DNS name resolution for `tgrac.telangana.gov.in` or `gisserver.neogeoinfo.in` in this runtime. The exact errors are retained in `phase1d/data/reports/arcgis_acquisition_report.json`.

### Approval checks

- HMDA 2008 schedule: template only; no complete Gazette village schedule populated.
- HMR 2025 schedule: template only; no complete 1,355-row Gazette village schedule populated.
- 36 excluded-village list: transcribed list exists, but name-only screening is not a code-based legal reconciliation.
- Human sign-off: blank template. `validate_signoff.py` correctly failed for both `hmda2008` and `hmr2025` due missing reviewer, schedule, code-crosswalk, geometry QA and signature fields.
- Boundary registry continues to mark both legal frames uncertified.

**Boundary result: NOT ACQUIRED / NOT APPROVED.**

## 2. Earth Engine exports

The local runtime does not have `earthengine-api` installed, no `ee` Python module, no Earth Engine credentials/configuration, and no approved boundary asset ID. The Earth Engine Code Editor is an authenticated user session and cannot be operated from this runtime.

The GEE scripts have been corrected and expanded, and JavaScript syntax checks pass:
- GHSL built-up and population exports: 2000, 2005, 2010, 2015, 2020 and 2025.
- Landsat Collection 2 Level-2 calendar-year composites: 2000, 2005, 2010, 2015, 2020 and 2025, plus partial 2026 YTD.
- Dynamic World July–October composites: 2016–2025, plus partial 2026 YTD; class probabilities and confidence-masked labels at 0.50, 0.60 and 0.70.

No export tasks were submitted or completed. The scripts require an approved boundary asset and release ID.

## 3. Raster manifest and checksum verification

`phase1e/config/raster_manifest.csv` is now populated with 30 planned raster records:
- 12 GHSL records (built-up and population, six epochs each).
- 11 Dynamic World records (2016–2025 full seasonal years plus 2026 partial YTD).
- 7 Landsat records (six calendar-year epochs plus 2026 partial YTD).

All 30 rows remain `pending_boundary_and_export`; boundary release IDs and SHA-256 values are intentionally blank. The integrity utility reports `blocked_pending_inputs`, 0 verified and 30 pending. It does not invent checksums.

## 4. Zonal analysis and spatial QA

The Phase 1E input validator was run against the available Metro Stations GeoPackage as a negative control. It correctly failed because a point layer is not an approved zone layer: it has no unique `zone_id`, `boundary_status`, or `boundary_release_id`. All 30 rasters were skipped because none is marked ready.

The zonal pipeline is therefore not run on unapproved geography. The scripts now enforce projected metre-based raster coverage calculations and ensure GHSL 2025 projections are not included in historical observed-growth CAGR calculations. Dynamic World class shares and confidence sensitivity have a dedicated workflow.

## 5. Epoch maps, tables and sensitivity results

The map renderer ran and reported 0 maps because no raster is marked ready. No zonal baseline tables, land-cover share tables, built-up sensitivity tables or empirical change results were generated. This is the correct outcome while source data are absent.

## 6. Code and test validation

- Python compilation: passed.
- Earth Engine JavaScript syntax checks (`node --check`): passed for all three scripts.
- Automated tests across Phase 1B, 1C, 1D and 1E: 15 passed.
- Raster integrity manifest check: no checksum errors; blocked because all 30 rows are pending.

Synthetic data are used only inside automated tests and are not included as Hyderabad empirical observations.

## 7. Exact inputs required to resume

1. Official HMDA 2008 polygon GeoPackage/Shapefile plus complete Gazette schedule crosswalk, or authenticated access to the source service from a network that can download the TGRAC layer.
2. Human reviewer sign-off confirming Gazette schedule completeness, village-code crosswalk, geometry QA and legal interpretation.
3. Earth Engine Asset ID for the approved HMDA 2008 boundary (and a separate HMR 2025 asset if a separate contemporary regional analysis is required).
4. Earth Engine Code Editor access to run the supplied exports, or downloaded GeoTIFFs from those exports.

Once those inputs are supplied, run `phase1e/src/run_analysis_pipeline.py` with the approved zone GeoPackage and populated manifest. It runs integrity checks, boundary/raster validation, zonal summaries, land-cover confidence sensitivity, built-up threshold sensitivity and epoch map rendering in sequence.

## Sources

- HMDA official website: https://www.hmda.gov.in/
- TGRAC GWP Village_Boundary metadata: https://tgrac.telangana.gov.in/arcgis/rest/services/GWP_Folder/GWP/MapServer/5
- GHSL built-up surface catalog: https://developers.google.com/earth-engine/datasets/catalog/JRC_GHSL_P2023A_GHS_BUILT_S
- GHSL population catalog: https://developers.google.com/earth-engine/datasets/catalog/JRC_GHSL_P2023A_GHS_POP
- Dynamic World catalog: https://developers.google.com/earth-engine/datasets/catalog/GOOGLE_DYNAMICWORLD_V1

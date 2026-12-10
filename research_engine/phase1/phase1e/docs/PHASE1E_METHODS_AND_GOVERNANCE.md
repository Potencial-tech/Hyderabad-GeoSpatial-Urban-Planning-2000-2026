# Phase 1E — Methods and governance

## Research questions
RQ1. How did built-up surface change across the fixed HMDA 2008 frame from 2000 to 2020?
RQ2. How did the spatial distribution and composition of land cover vary across metropolitan subregions from 2015 onward?
RQ3. How did estimated population distribution change, and how sensitive are density patterns to population product choice?
RQ4. Which subregions show evidence of compact growth, edge expansion or fragmented development?
RQ5. How do patterns differ between the fixed HMDA 2008 frame, GHMC urban core and expanded HMR 2025 planning frame?

## Hypotheses to test (not findings)
H1. Built-up surface increased over the historical epochs in the fixed 2008 frame.
H2. Built-up expansion is spatially heterogeneous, with different rates across subregions.
H3. Land-cover transitions to built-up are associated with proximity to major transport corridors and pre-existing urban centres.
H4. Population growth and built-up growth are spatially mismatched in at least some subregions.
H5. The apparent pattern of metropolitan growth changes when the 2025 expanded boundary is used; this is a boundary-composition effect and must not be misread as temporal growth.

## Boundary gate
Only a boundary release with status `approved_for_research` can be used for published zonal outputs. Phase 1D's human sign-off and release manifest are mandatory. Every result row must retain `boundary_frame`, `boundary_release_id`, source layer and source vintage.

## Temporal comparability
- GHSL-BUILT-S R2023A supports five-year epochs. It is a spatial-temporal modelled/interpolated product; do not describe its values as direct pixel-by-pixel observations for every epoch.
- Dynamic World V1 starts in June 2015 and is continuously updated. Use annual windows with identical seasonal windows across years where possible; export class probabilities and label summaries. Do not use the 2015 partial year as a full annual baseline.
- Landsat Collection 2 Level-2 requires QA_PIXEL masking and documented scale factors. Sensor transitions and seasonal windows must be recorded.
- ESA WorldCover 2020 and 2021 are useful independent thematic snapshots, not a long annual series.
- GHSL-POP and WorldPop are separate model families. Do not splice their time series without overlap-period validation and sensitivity reporting.

## Core processing sequence
1. Verify the Phase 1D approved boundary release.
2. Download source rasters and preserve original files.
3. Record metadata and SHA-256 checksums in the raster manifest.
4. Reproject zones and rasters to a documented common metric grid where necessary; use nearest-neighbour for categorical rasters and an explicitly justified resampling method for continuous surfaces.
5. Apply nodata and confidence masks; report valid-pixel coverage.
6. Compute zonal built-up surface, population totals/density and land-cover class shares.
7. Compute change only for matched product versions, epochs, grid definitions and fixed geographic frame.
8. Produce sensitivity analyses for confidence threshold, season window, raster alignment and alternative population product.
9. Export machine-readable tables and QA logs; independently review maps and summary tables.

## Minimum QA gates
- Every raster has source URL, product/version, epoch, CRS, resolution, nodata, license and checksum.
- Every zone layer has a boundary release ID and approved status.
- No empty/invalid geometries; unique zone IDs.
- Valid-pixel coverage is reported per zone; default publication threshold 90% is a screening rule and may be changed only with documented rationale.
- Built-up fraction above 100% is flagged, not silently clipped.
- No growth rate is calculated from zero or missing baseline values.
- No annual 2026 result is described as full-year before the complete 2026 acquisition period and processing are available.
- All outputs are labelled descriptive/associational; spatial association does not establish causality.

## Planned outputs
- `builtup_zonal_baseline.csv`
- `landcover_zonal_baseline.csv`
- `population_zonal_baseline.csv`
- `change_metrics.csv`
- `input_validation.json`
- maps by epoch and fixed boundary frame
- reproducibility manifest and methods appendix

## Not included in this phase
Causal attribution, calibrated urban growth forecasts, transport network accessibility modelling, heat exposure modelling, and policy optimisation. These require separate data and designs after the descriptive baseline is validated.

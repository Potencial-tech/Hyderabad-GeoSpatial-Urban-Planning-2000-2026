# Phase 1E completion report

**Status:** analytical framework and reproducible starter pipeline prepared. No Hyderabad-wide empirical results are claimed.

## Delivered
- GHSL built-up surface and population export scripts for Earth Engine.
- Dynamic World annual seasonal probability/class export script.
- Raster manifest template and indicator dictionary.
- Fail-closed boundary and raster input validator.
- Zonal baseline calculator for built-up surface and population, with coverage diagnostics and change-rate output.
- Research questions, testable hypotheses, comparability rules, QA gates and limitations.
- PostGIS result-table schema and synthetic tests.

## Existing input inventory
Phase 1C's current harmonisation report records one standardised layer (25 metro station points) and five pending administrative boundary layers. Phase 1D explicitly records that the legal HMDA 2008 and HMR 2025 geometries and Gazette schedules are not yet certified. No Phase 1E zonal analysis can therefore be run legitimately against the metropolitan study frame at this point.

## Validation
The local tests use a synthetic 2x2 raster and synthetic polygon. They verify area aggregation and fail-closed rejection of an unapproved boundary. They are software tests, not Hyderabad observations.

## Important methodological choices
- GHSL built-up surface and population historical epochs: 2000, 2005, 2010, 2015, 2020.
- GHSL 2025/2030 are modelled/projection values; not treated as observed outcomes.
- Dynamic World: July–October annual windows, 2016–2025 in the provided starter, with 0.60 top-class probability threshold and recommended sensitivity at 0.50/0.70.
- 2015 is excluded from full-year Dynamic World comparisons because availability begins in June 2015.
- Population products are not spliced across GHSL and WorldPop without overlap-period validation.
- Full-year 2026 results are not claimed; any partial-year result must specify exact acquisition dates.

## Outstanding
1. Complete Phase 1D boundary acquisition and human approval.
2. Run Earth Engine exports with the approved boundary release.
3. Complete raster metadata/checksum manifest and local input validation.
4. Run zonal analysis, coverage review, sensitivity checks and map review.
5. Publish only after independent research QA.

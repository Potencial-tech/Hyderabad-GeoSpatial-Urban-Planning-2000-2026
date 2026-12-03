# Empirical Analysis Protocol

## Boundary gating
No clipping, area statistics, grid aggregation or spatial model is valid until the 2008 HMDA and 2025 HMR polygons have each been reconstructed from their authoritative village schedules, independently checked and certified. Keep the versions separate. Store certified boundaries in `raw/boundaries/` with a manifest, source schedule, CRS, geometry checks and computed area.

## Landsat
Use Collection 2 Level-2 surface reflectance and surface-temperature products. Preserve scene IDs, acquisition times, cloud percentages, processing metadata and QA_PIXEL/QA_RADSAT. Apply QA masks and product scale/offset factors from each product's metadata. Do not mix raw DN and scaled products. Build seasonally comparable composites by year/epoch. Landsat 7 SLC-off gaps after 2003 require explicit gap-aware coverage reporting. Cross-sensor harmonisation is required before long-term trend comparison.

Indicative indices after band mapping is verified:
- NDVI = (NIR - Red) / (NIR + Red)
- NDBI = (SWIR1 - NIR) / (SWIR1 + NIR)
- MNDWI = (Green - SWIR1) / (Green + SWIR1)

LST must be derived from the Collection 2 ST product using documented product scaling. Sentinel-2 has no thermal band and is not an LST source.

## Census
Retain each original administrative code, unit name, table identifier, reference year, rural/urban status and source URL. Do not merge 2001 and 2011 records by name alone. Build a reviewed crosswalk to a stable analytical geography. Preserve village/town/ward distinctions. Label any interpolated or projected population as an estimate, never census observation.

## TGRAC LULC
Request/download original geodatabase or shapefile, class legend, scale/resolution, projection, metadata and accuracy report for both cycles. Preserve native class codes. Build a transparent class crosswalk before change matrix calculation. Do not infer class equivalence from labels alone.

## GHSL
Use named product release and epochs; capture resolution, CRS, epoch, product version and download tile IDs. Treat as modelled harmonised ancillary data, not official Census counts.

## Climate
IMD 0.25° daily rainfall is regional context and too coarse for neighbourhood-scale rainfall inference. Keep IMD and ERA5-Land as separate products, document aggregation methods and missing values, and distinguish station observations from reanalysis.

## Mobility
A current OSM extract describes mapped present-day roads, not historic road-network states. Historical network claims require dated OSM snapshots or official road opening records. Congestion requires measured traffic counts/speeds/delays or a separately validated model.

## Statistical inference and reporting
Use spatial cross-validation for predictive models. Report sample size, spatial unit, spatial resolution, temporal coverage, uncertainty and sensitivity to boundary version. Correlations alone do not establish causality. Facility proximity is not infrastructure capacity. Distinguish observed data, modelled products, estimates and scenarios in every table/map.

## Required QA gates
1. File integrity: source, licence, timestamp, checksum and size.
2. Raster integrity: CRS, transform, bounds, dimensions, scale/offset, nodata, valid-pixel fraction and mask.
3. Vector integrity: CRS, geometry validity, duplicates, feature count, attributes and extent.
4. Tabular integrity: table/sheet name, headers, types, missingness, duplicate keys and code validity.
5. Spatial integrity: intersection with certified boundary, coverage percentage and sliver checks.
6. Temporal integrity: acquisition/reference date and comparable seasonal window.

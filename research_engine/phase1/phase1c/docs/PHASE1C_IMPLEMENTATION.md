# Phase 1C implementation and operational controls

## Objective
Create one controlled path from heterogeneous Phase 1 data sources to analysis-ready geospatial layers, while preserving raw source lineage and keeping the 2008 and 2025 legal geographies distinct.

## Processing contract
1. Preserve original downloads in `data/raw`; never overwrite them.
2. Register each source in `phase1c/config/layer_manifest.csv` with URL, vintage and licence. Unknown values remain explicit.
3. Reject inputs without a declared CRS. Never guess/assign a CRS based on visual appearance.
4. Validate geometry null/empty/validity and declared geometry family. Invalid geometry fails by default; repair is opt-in and must be documented.
5. Preserve original attributes as JSON and add stable feature keys and provenance fields.
6. Export exchange data to EPSG:4326 GeoParquet. Project to EPSG:32644 for metric area/distance calculations.
7. Load to PostGIS with spatial indexes. Run analytical overlays in Apache Sedona over GeoParquet or PostGIS-exported data.
8. Store every processing run report and source checksum alongside outputs.

## Boundary reconciliation gates
- `hmda2008` and `hmr2025` are separate legal frames.
- Use Phase 1B's Gazette schedules and village-code crosswalk. Gazette names are immutable source values; aliases live in a separate crosswalk, not in-place replacements.
- The 36 HMR 2025 exclusions must be checked against the village code list and not merely name-matched.
- Do not use the 2025 HMR polygon as a retrospective 2008 study mask.
- Do not use the TGRAC TCUR HMDA candidate as an authoritative polygon without schedule reconciliation and written vintage/source confirmation.
- The GHMC ward layer is a separate nested analytical geography; record its vintage and source. Do not assume a current ward structure from Census 2011 digitisation.
- Certification requires: full schedule match; no unmatched legal units; no duplicate code conflicts; valid polygon topology; no unexplained gaps/overlaps; area plausibility against the legal reference; source checksum; human review and signed QA report.

## Canonical database model
- `hmr.layer_registry`: source/layer metadata and processing status.
- `hmr.feature_store`: harmonised feature records, original attribute JSON, EPSG:4326 geometry and EPSG:32644 geometry.
- `hmr.boundary_registry`: legal frame certification status.
- `hmr.boundary_certification_events`: auditable certification evidence.

## Current run status
The only acquired feature layer carried forward from Phase 1 is Lakeer Metro Stations (25 point features; source vintage unknown; upstream licence must be verified). Phase 1C's code is tested on synthetic geometries. Other rows are pending because the official boundary and service downloads have not yet been locally acquired. No citywide density, accessibility, land-use, growth, ward or village statistics are claimed by this package.

## Next execution sequence
1. Complete Phase 1B boundary downloads and schedule reconciliation on an internet-enabled workstation.
2. Download the remaining catalogue layers; update `input_path`, source vintage and licence.
3. Run manifest validation and harmonisation; inspect each layer report.
4. Start PostGIS and load standardized GeoParquet layers.
5. Run Sedona overlays only after boundary certification.
6. Freeze a versioned data release with SHA-256 checksums, licence register and QA reports before Phase 2 exploratory analysis.

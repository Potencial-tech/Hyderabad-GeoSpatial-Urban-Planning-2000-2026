# Phase 0.1.3 — Metropolitan Boundary Validation, GIS Database & Analytical Grids

**Status:** Validation specification and reproducible scripts prepared. Final certified polygons and grids are NOT included because the source geometries and gazette schedules have not yet been downloaded and reconciled in this execution environment.

## Current source audit update

The TGRAC public catalogue exposes several candidate village polygon sources:

- TIS / Tank Information System, layer 10: Village Boundary; includes `vlgcd11`, `VILLAGE_NAME`, `MANDAL_NAME`, `DISTRICT_NAME`, `REVENUE_NAME`; statewide extent; source CRS WGS 84 Lambert Conformal Conic.
- TIS Query service, layer 2: Village_Boundary; similar village code/name fields; geographic extent covering Telangana.
- LIS / Land Information System, layer 40: Village Boundary; fields `District`, `Mandal`, `Village`, `DMV_1991`; geographic extent covering Telangana.
- RRR service, layer 79: Village Boundary; candidate regional subset; EPSG:32644.
- HMDA service, layer 3: VILLAGE; candidate HMDA-specific subset.

TIS layer 10 is the primary candidate for broad village geometry; LIS layer 40 and TIS Query layer 2 are independent cross-checks. None is automatically the 2008 or 2025 legal boundary until vintage, coverage, geometry and schedule matches are proven.

## Legal target values

### 2025
G.O.Ms.No.68 dated 12-03-2025: 1,355 revenue villages, 104 mandals, 11 districts, approximately 10,472.723 km²; Notification-I lists 36 excluded villages and Notification-II lists included villages.

### 2008
G.O.Ms.No.570 dated 25-08-2008. HMDA's current website reports 7,257 km², while the order text uses "about 7,100 km²". Preserve both statements in the audit; do not certify until the full legal schedule and contemporary geometry reconcile.

## Local execution

Install dependencies:

```bash
python -m pip install -r requirements.txt
```

1. Download candidate village layers:

```bash
python scripts/download_candidate_layers.py
```

2. Populate the gazette schedule templates from the official PDFs:

- `templates/gazette_2025_included_1355.csv`
- `templates/gazette_2025_excluded_36.csv`
- `templates/gazette_2008_schedule.csv`

3. Match the 2025 gazette list against candidate geometry:

```bash
python scripts/match_schedule_to_geometry.py   --schedule templates/gazette_2025_included_1355.csv   --geometry data/raw/tis_village_boundary_layer10.geojson   --outdir reports/match_2025   --district-field DISTRICT_NAME --mandal-field MANDAL_NAME --village-field VILLAGE_NAME   --code-field vlgcd11
```

4. Review ambiguous and unmatched records manually. No fuzzy name match is accepted automatically. Record documented decisions in the schedule's `manual_match` and `manual_match_reason` fields.

5. Build a dissolved legal-membership polygon only after every schedule row is uniquely reviewed:

```bash
python scripts/build_boundary_and_grids.py   --geometry data/raw/tis_village_boundary_layer10.geojson   --schedule reports/match_2025/reconciled_schedule.csv   --name HMR_2025_NOTIFIED   --expected-area-km2 10472.723
```

The script creates a GeoPackage boundary, area/validity report, and clipped 500 m / 1 km grids. It checks area but does not legally certify the source.

## GIS database schema

GeoPackage: `Hyderabad_Metropolitan_Boundaries.gpkg`

Recommended layers:
- `candidate_village_tis10`
- `candidate_village_lis40`
- `candidate_village_tisquery2`
- `hmda_2008_fixed` (only after validation)
- `hmr_2025_notified` (only after validation)
- `ghmc_boundary_<vintage>`
- `ghmc_wards_<vintage>`
- `grid_500m_hmr2025`
- `grid_1km_hmr2025`
- `grid_500m_hmda2008`
- `grid_1km_hmda2008`

Every boundary layer must have metadata fields: `boundary_id`, `legal_order`, `legal_date`, `source_layer`, `source_vintage`, `area_km2`, `validation_status`, `validation_date`, `notes`.

## Validation acceptance gates

### Gate A — legal membership
- 2025 included schedule has exactly 1,355 unique district+mandal+village records.
- 2025 excluded schedule has exactly 36 unique records.
- 104 mandals and 11 districts are represented in the included schedule.
- Every included village has one reviewed polygon match.
- Excluded records are reconciled and not accidentally included.
- All manual matches have evidence and reviewer details.

### Gate B — geometry
- Correct CRS recorded; reproject to EPSG:32644 for metric area and grid work.
- No null or empty geometries.
- Geometry validity checked and repaired only with logged operations.
- Dissolved polygon has no unintended multipart gaps/overlaps.
- Candidate sources compared spatially and by village code.
- Area compared with notified figure. Investigate, never force-fit.

### Gate C — grids
- Generate 500 m primary and 1 km sensitivity grids after boundary acceptance only.
- Stable cell IDs derive from a fixed grid origin and cell size.
- Edge cells are clipped to boundary; retain full-cell area and clipped area separately.
- Each grid references a named boundary vintage.
- Do not reuse 2008 grid IDs for 2025.

## Area comparison caution

A notified area may be rounded or calculated using a different geodesic/projected method. Report:
- planar area in EPSG:32644,
- geodesic area on WGS84 ellipsoid,
- stated government area,
- absolute and percentage difference.

The legal order and village membership control; area is a reconciliation check, not a reason to scale or buffer the polygon.

## Current limitations

The web research pass verified layer catalogues and official HMDA summary figures. The execution environment used to generate this package could not download the TGRAC geometries or government PDFs, so it is not truthful to claim that a final GeoPackage, village join, area validation or grid has been completed. This package enables the next local run and records exactly what remains open.

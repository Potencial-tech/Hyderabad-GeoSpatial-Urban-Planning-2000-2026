# Hyderabad GeoData Acquisition Engine — Phase 1B completion report

## Delivery status
Phase 1B's **source verification, legal-source register, GIS service discovery, acquisition scripts, schedule templates, 36-village exclusion cross-check and QA workflow** are delivered.

The **final spatial boundary files are not yet certified or present**. The current execution environment could not connect directly to the external HMDA/TGRAC/ArcGIS hosts for bulk feature downloads. The web research verified the source documents and REST layer metadata, but a service metadata page is not the same as a downloaded polygon dataset. Therefore the 2008 HMDA and 2025 HMR geometries remain pending local execution and schedule reconciliation.

## Verified legal reference facts
- G.O.Ms.No.570 dated 25-08-2008: original HMDA/HMR declaration. Official PDF hosted by HMDA.
- G.O.Ms.No.68 dated 12-03-2025: expanded HMR declaration. It specifies 1,355 revenue villages, 104 mandals, 11 districts and approximately 10,472.723 km². Notification-I lists 36 villages excluded from the previous HMR for the proposed FCDA.
- HMDA's current page describes the 2008 jurisdiction as 7,257 km², while the 2008 GO text itself uses an approximate 7,100 km² description. Both values are retained with provenance; neither is used as a substitute for measured GIS area.

## GIS candidates found
- TGRAC GWP mandal and village polygons (MapServer layers 4 and 5).
- TGIIC BaseLayers village polygons (layer 4), with district/mandal/village and Census 2011 fields.
- TGRAC TCUR HMDA Boundary candidate (layer 52), RRR candidate (layer 51), GHMC candidate (layer 45) and ward candidate (layer 55).
- GHMC GIS service via NeoGeoInfo: municipal corporation boundary (layer 4) and ward boundaries (layer 11).

The TCUR layer labelled “Regional Ring Road - 8589 Sq.Km” is explicitly **not** a substitute for the 2025 HMR legal area of 10,472.723 km². The HMDA Boundary layer's vintage is not declared and it must be tested against both legal schedules before it can be assigned to 2008 or 2025.

## Included
- `phase1b/config/boundary_sources.csv`
- `phase1b/config/hmr_2025_excluded_36.csv`
- Gazette schedule templates for 2008 and 2025
- `phase1b/src/download_arcgis_rest.py`
- `phase1b/src/build_boundary_frames.py`
- `phase1b/src/qa_boundaries.py`
- `phase1b/docs/PHASE1B_BOUNDARY_ACQUISITION.md`
- Automated tests (5 passing)

## Exact remaining gates
1. Run the ArcGIS REST downloader from an internet-enabled workstation.
2. Populate all Gazette schedule rows in the provided templates; include village codes where available and preserve the Gazette spelling.
3. Reconcile spelling variants through a separate alias table; do not overwrite the original legal name.
4. Build the 2008 and 2025 boundary unions from schedule-matched village polygons, adding municipal components only where the relevant legal schedule requires them.
5. Compare geometry area to the legal reference area; inspect topology, gaps, overlaps and unmatched schedule entries.
6. Obtain HMDA/TGRAC confirmation of boundary vintage, authoritative status and reuse terms.
7. Freeze the final boundaries as versioned GeoPackage/GeoParquet layers with source checksum and QA report.

## Research safeguard
Until those gates pass, use neither the TGRAC HMDA candidate nor an approximated polygon as the longitudinal 2008 frame. Use the legal 2008 boundary as the target definition, but mark spatial analysis “boundary pending”. The 2025 frame is a separate contemporary planning geography. Never interpret changes in area caused by a boundary expansion as urban growth.

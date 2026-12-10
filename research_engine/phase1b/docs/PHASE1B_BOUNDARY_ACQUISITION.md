# Phase 1B — Official boundary acquisition and spatial integration

## Status
**Legal-source verification and acquisition engineering completed; official polygon download and final legal-geometry certification remain pending an internet-enabled execution and full schedule matching.** This is a deliberate fail-closed status, not a claim that the boundaries have already been downloaded.

## Verified legal instruments
1. HMDA 2008 jurisdiction: G.O.Ms.No.570, 25 August 2008. Official HMDA PDF: https://www.hmda.gov.in/wp-content/uploads/2020/07/OT8.pdf
2. Expanded HMR: G.O.Ms.No.68, 12 March 2025. Official HMDA download page lists this order. The HMDA-linked document URL is in `config/boundary_sources.csv`; a publicly accessible copy was also located at https://naredcotelangana.com/wp-content/uploads/2025/04/G.O.Ms_.No_.68-dt.12.03.2025-HMDA-Act-2008-Act-No.8-of-2008-Declaration-of-Hyderabad-Metropolitan-Region-2.pdf

G.O.68 declares 1,355 revenue villages in 104 mandals across 11 districts and an area of 10,472.723 km². Notification-I excludes 36 villages from the former HMR for the proposed FCDA. `config/hmr_2025_excluded_36.csv` records those names as transcribed from the notification; spelling and codes must be reconciled to official village IDs.

G.O.570's schedule includes GHMC, Sangareddy Municipality, Bhuvanagiri Municipality and the listed villages. Its order text says approx. 7,100 km²; HMDA's current public page reports the 2008 jurisdiction as 7,257 km². Keep this source-area discrepancy visible; do not force one value into the GIS.

## GIS service discoveries
- TGRAC GWP service: `https://tgrac.telangana.gov.in/arcgis/rest/services/GWP_Folder/GWP/MapServer`
  - layer 4 Mandal Boundary
  - layer 5 Village_Boundary
  - layer metadata describes WGS84 EPSG:4326, polygon geometry, query formats JSON/AMF, max 1,000 records.
- TGIIC BaseLayers service: `https://tgrac.telangana.gov.in/arcgis/rest/services/TGIIC_Folder/BaseLayers/MapServer/4`
  - Village_Boundary polygon layer; EPSG:4326; fields include District, Subdistt, V_Name, villcode and Census 2011 population attributes. Use as a secondary name/code and historical demographic reference, not as proof of contemporary boundaries.
- TGRAC TCUR service:
  - layer 52 HMDA Boundary candidate; projected WGS84 UTM Zone 44N; only attributes FID, Id, Area visible in metadata. Vintage not declared.
  - layer 51 Regional Ring Road - 8,589 sq.km candidate. This is NOT the same as the 2025 HMR legal area (10,472.723 km²); do not substitute it.
  - layer 45 GHMC Boundary candidate; layer 55 Ward Boundary candidate.
- GHMC GIS service via NeoGeoInfo:
  - layer 4 Municipal Corporation Boundary
  - layer 11 Ward Boundaries with ward/circle/zone fields, EPSG:32644.

## Boundary construction rules
- 2008 HMDA: select geometries using the full legal schedule in G.O.570. The order also names GHMC and two municipalities; these components must be represented and checked separately where they are not represented as revenue villages.
- 2025 HMR: select all 1,355 revenue villages from Notification-II. Excluded 36 villages in Notification-I must not be included. Cross-check district/mandal/village identifiers and area.
- GHMC: compare TGRAC TCUR and GHMC GIS service candidates. Do not silently choose whichever polygon has the most convenient area.
- No raw area comparison across changing boundaries for urban-growth measurement.
- Use UTM Zone 44N (EPSG:32644) for local area calculations; retain original CRS and transform copies only.

## Run
```bash
pip install -r requirements.txt
python phase1b/src/download_arcgis_rest.py --layers tgrac_village_gwp tgrac_mandal_gwp tgiic_village tcur_hmda_candidate tcur_ghmc_candidate tcur_wards_candidate ghmc_municipal_candidate ghmc_wards_candidate
```
The script first asks each service for object IDs, then downloads features in service-sized batches. It writes GeoJSON and `data/reports/arcgis_download_report.json`.

Populate the complete schedule templates from the Gazette PDFs:
- `phase1b/config/hmda_2008_village_schedule_TEMPLATE.csv`
- `phase1b/config/hmr_2025_village_schedule_TEMPLATE.csv`

Rename completed files to `hmda_2008_village_schedule.csv` and `hmr_2025_village_schedule.csv`. Do not leave template rows. Preserve original spellings and include page references. Add a separate alias table for name variants rather than overwriting Gazette spellings.

Build legal-schedule-selected village unions:
```bash
python phase1b/src/build_boundary_frames.py --frame hmda2008 --schedule phase1b/config/hmda_2008_village_schedule.csv
python phase1b/src/build_boundary_frames.py --frame hmr2025 --schedule phase1b/config/hmr_2025_village_schedule.csv
```
The builder fails if any row is blank, template-only or unmatched. It outputs union geometry, matched village GeoPackage and unmatched CSV for remediation.

Run geometry/area checks:
```bash
python phase1b/src/qa_boundaries.py phase1b/data/raw/boundaries/tcur_hmda_candidate.geojson phase1b/data/raw/boundaries/tcur_ghmc_candidate.geojson phase1b/data/raw/boundaries/ghmc_municipal_candidate.geojson
```

## Known limitations and data requests
- Public web metadata is not a substitute for downloaded feature geometry.
- HMDA's public GOs page lists both legal orders, but the 2025 HMDA-linked file may require browser access; the mirror copy is a secondary host.
- TGRAC service metadata does not declare the administrative vintage or a reuse licence. Seek written confirmation from TGRAC/HMDA before publication or redistribution.
- The GWP layer's exact field schema should be read at download time; the downloader preserves full attributes. If fields differ, adapt `build_boundary_frames.py` candidate field names.
- HMDA 2008 schedule and HMR 2025 1,355-row schedule must be fully transcribed/checked before union.
- GHMC ward count and current administrative arrangement must be verified against the dated official notification.

## Phase 1B acceptance checklist
- [x] Find official G.O.570 and G.O.68 legal sources.
- [x] Extract HMR 2025 legal headline counts and 36 exclusions.
- [x] Locate TGRAC village/mandal boundary services.
- [x] Locate separate HMDA, GHMC and ward boundary GIS candidates.
- [x] Create reproducible ArcGIS REST download workflow with pagination.
- [x] Create fail-closed legal schedule matching and geometry QA scripts.
- [ ] Download official/candidate GIS geometry on an internet-enabled machine.
- [ ] Populate and reconcile all 2008 and 2025 Gazette schedules.
- [ ] Validate topology, overlaps, gaps, area and legal village counts.
- [ ] Obtain written confirmation of boundary vintage/licence from HMDA/TGRAC.
- [ ] Freeze and version the approved 2008 HMDA, 2025 HMR and GHMC boundary frames.

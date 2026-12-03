# Research phase status — 3 December 2026

| Phase | Current status | Evidence and remaining blockers |
|---|---|---|
| 0 | Source and data audit | Six Census files for Hyderabad and Rangareddy are present locally and match their acquisition SHA-256 records. These local raw files are Git-ignored. The two-district inventory is not complete HMR coverage. |
| 0.1 | Boundary reconstruction and certification | Official 2008 GO 570 and 2025 GO 68 PDFs were acquired and hashed. Text schedule extracts contain 849 (2008), 1,355 included (2025), and 36 excluded (2025) rows; they are unreviewed against the page images. TGRAC candidate geometry was inventoried and checked. Neither legal boundary is certified. See `metadata/boundary_certification.json`, `metadata/boundary_schedule_extraction_summary.json`, `metadata/boundary_schedule_candidate_match_summary.json`, and `metadata/boundary_candidate_geometry_qa.csv`. |
| 0.2 | Historical source acquisition | The local Census inventory includes two 2001 DCHBs and four 2011 PCA/DCHB files, all for Hyderabad and Rangareddy. The two 2011 PCA workbooks were structurally inspected; a reviewed crosswalk and complete study-area coverage are absent. Landsat, TGRAC LULC, GHSL, Sentinel-2, climate, OSM and agency records have not been acquired. |
| 0.2.1 | Data acquisition kit | Acquisition and audit workflows are present. Remote sensing scene search remains gated on boundary certification. The TGRAC LULC request draft has not been sent. |
| 1–3 | Harmonisation, empirical analysis, scenarios | Blocked pending certified boundaries and complete/QA-passed datasets. No spatial trends, causal effects, predictive models, or future scenarios are claimed. |
| Limited descriptive result | 2011 Census district totals | A reproducible script reads the published DISTRICT/Total row for Hyderabad and Rangareddy and validates five arithmetic identities. Results describe 2011 districts only, not HMDA 2008, HMR 2025, or change over time. See `scripts/analyze_census_2011_district_totals.py`. |
| Engineering checks | Python CI and local validation | CI installs `requirements.txt`, compiles the project scripts, runs unit tests, executes the data-independent preflight and quick audit on Ubuntu and Windows. The preflight can pass code health while reporting empirical data and boundaries as blocked. |

## Boundary evidence notes

- The 2008 government order table yields 849 village rows and lists GHMC, Sangareddy Municipality and Bhuvanagiri Municipality separately. Exact normalized mandal+village comparison to one TGRAC HMDA/ORR/GHMC candidate yields 408 unique candidate rows, 440 unmatched rows and one ambiguous row. This is a diagnostic only.
- The 2025 order yields 1,355 included rows and 36 excluded rows. The included text extraction has a duplicate normalized row and serial anomalies. Exact normalized mandal+village comparison yields 371 unique candidate rows, 980 unmatched rows and four ambiguous rows for included villages; the excluded list has 10 unique candidates and 26 unmatched rows.
- The TGRAC 972-feature HMDA/ORR/GHMC village candidate has one invalid geometry, 16 missing candidate keys and one duplicated key. Its projected feature-area sum is about 7,256.9 km². The separate TGRAC HMDA boundary candidate is about 7,266.4 km². These values do not certify legal scope or resolve the 2008 order's approximate 7,100 km² wording.
- TIS and TIS Query each return 10,926 statewide attribute rows. Among unique shared 2011 village codes, mandal fields differ in 4,419 and district fields in 1,156. LIS returns 10,912 rows. Attribute agreement does not establish geometry agreement or the correct legal vintage.
- Acquired source documents and candidate geometry are kept in Git-ignored `raw/` and `interim/` folders. Their provenance, hashes, service URLs and limitations are recorded in tracked metadata. Reuse terms were not confirmed; raw sources are not committed.

## Census scope note

The 2011 descriptive result is intentionally limited to the official district totals for Census codes 536 and 537. It is not an estimate for either planning boundary. The 2001 PDFs have not been transcribed into comparable analytic observations, and no 2001–2011 change is calculated. No screenshot or package archive is treated as proof that a dataset was acquired.

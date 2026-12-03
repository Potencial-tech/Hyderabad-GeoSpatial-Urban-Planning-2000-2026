# Phase 0.1.2 — Revenue Village GIS Reconstruction & Metropolitan Boundary Reconciliation

**Status:** Source discovery and reconstruction workflow prepared. Official schedule-to-polygon join and geometry certification remain pending local acquisition/processing.

## New high-value finding

TGRAC publishes multiple administrative GIS services with village polygons:

1. `TIS_Folder/Tank_Information_System/MapServer/10` — Village Boundary, polygon. Fields include `vlgcd11`, `VILLAGE_NAME`, `MANDAL_NAME`, `DISTRICT_NAME`, `REVENUE_NAME`, `STATE_NAME`, `DMV`, `Shape_Area`. Source CRS is a WGS84 Lambert Conformal Conic projection.
2. `HMDA_Folder/HMDA/MapServer/3` — VILLAGE, polygon. Fields include `Village`, `New_Mandal`, `New_Distri`, `Mandal`, `District`, `Juridictio`, and `a`; extent is a limited Hyderabad-region footprint in EPSG:4326.
3. `RRR_Folder/RRR/MapServer/79` — Village Boundary, polygon. Fields include `vlgcd11`, `VILLAGE_NAME`, `MANDAL_NAME`, `DISTRICT_NAME`, etc.; source CRS EPSG:32644; extent covers the RRR/HMR region.

These are candidate geometries, not proof of the legal vintage. Compare the three sources and the legal village schedule.

## Legal basis

G.O.Ms.No.68 dated 12-03-2025 states:
- 36 revenue villages are excluded from the previous HMR (Notification-I).
- 1,355 revenue villages across 104 mandals and 11 districts are included in the reconstituted HMR (Notification-II).
- Notified area: about 10,472.723 sq km.
- Earlier HMR orders are superseded.

The legal schedule is the authoritative membership list. GIS service polygons are candidate geometry sources. Build the 2025 polygon by matching every gazetted village row to an authoritative village polygon, then dissolving only the verified 1,355 matches.

## 2008 reconstruction caveat

HMDA currently reports 7,257 sq km for the 2008 jurisdiction, while the text of G.O.Ms.No.570 uses "about 7,100 sq km". HMDA's web pages also contain inconsistent village-count descriptions. The 2008 boundary must therefore be reconstructed from the full original schedule and the administrative geometry vintage applicable in 2008. Do not use the present-day 2025 village boundaries as if they were 2008 geometry without documenting boundary changes.

## Run locally

```bash
python -m pip install -r requirements.txt
python scripts/download_village_layers.py
```

This downloads candidate village layers from TGRAC ArcGIS REST. Then populate the legal schedule templates in `templates/` from the government notification PDFs.

```bash
python scripts/reconcile_village_schedule.py   --schedule templates/gazette_2025_village_schedule.csv   --geometry data/raw/tgrac_tis_village_boundary.geojson   --outdir data/processed/2025
```

The script produces exact/ambiguous/unmatched match reports. It does NOT fuzzy-accept village names. Only exact normalized district+mandal+village matches are automatically accepted. Review all unmatched/ambiguous rows manually and populate `manual_match` only with documented evidence.

## Official sources

- HMDA: https://www.hmda.gov.in/
- G.O.Ms.No.68 official HMDA PDF: https://www.hmda.gov.in/wp-content/uploads/2020/07/HMDA-Expansion-GO-68.pdf
- BuildNow government GO index: https://buildnow.telangana.gov.in/go-and-act/
- TGRAC TIS service: https://tgrac.telangana.gov.in/arcgis/rest/services/TIS_Folder/Tank_Information_System/MapServer
- TGRAC HMDA service: https://tgrac.telangana.gov.in/arcgis/rest/services/HMDA_Folder/HMDA/MapServer
- TGRAC RRR service: https://tgrac.telangana.gov.in/arcgis/rest/services/RRR_Folder/RRR/MapServer
- TGRAC Master Administrative Boundary: https://tgrac.telangana.gov.in/arcgis/rest/services/Master_Administrative_Folder/Master_Administrative_Boundary/MapServer

## Acceptance criteria

### HMR 2025
- Gazette schedule contains exactly 1,355 unique district+mandal+village entries.
- Mandal count = 104; district count = 11.
- Notification-I exclusion schedule contains 36 unique rows.
- Each of the 1,355 rows has exactly one reviewed polygon match.
- No Notification-I excluded village is included in final HMR 2025 dissolve unless legally listed in Notification-II (check carefully for same-name ambiguity).
- Dissolved geometry is valid and area is compared with 10,472.723 sq km.
- Any area difference is explained; never force-fit geometry.

### HMDA 2008
- Reconstruct from G.O.Ms.No.570 schedule and contemporary administrative units.
- Reconcile HMDA's 7,257 sq km summary against the GO's "about 7,100 sq km" wording.
- Do not certify until village/municipal units, historical changes and area methodology are documented.

### Cross-vintage
- Keep 2008 and 2025 geometries separate.
- Build a village crosswalk for splits, mergers, renamed villages and mandal/district reorganisation.
- Retain source codes, source names and all manual match decisions.

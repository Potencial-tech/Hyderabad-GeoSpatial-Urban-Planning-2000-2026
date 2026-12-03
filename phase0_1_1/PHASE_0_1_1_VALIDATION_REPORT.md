# Phase 0.1.1 — Official Boundary Acquisition & Validation

**Audit date:** 3 December 2026  
**Status:** Legal-source acquisition and documentary verification completed; GIS geometry acquisition/validation remains open.

## Executive result

The official legal sources are now identified:

- HMDA's official site confirms the 2008 jurisdiction was constituted by G.O.Ms.No.570 dated 25-08-2008 and reports 7,257 sq km.
- HMDA's official site confirms G.O.Ms.No.68 dated 12-03-2025 declared the reconstituted HMR as 10,472.723 sq km, 1,355 revenue villages, 104 mandals and 11 districts.
- The complete text of G.O.Ms.No.68 and its Notification-I (36 villages excluded) and Notification-II (1,355 villages included) is available as an indexed PDF.
- The complete text of G.O.Ms.No.570 and its village schedule is available on HMDA's official website.

## Critical documentary inconsistency: 2008 baseline

The 2008 source material needs reconciliation before a polygon is certified:

1. G.O.Ms.No.570's order text describes the notified area as "about 7,100 sq km" and its schedule includes GHMC, Sangareddy Municipality, Bhuvanagiri Municipality and a district-wise village schedule.
2. HMDA's current homepage reports the 2008 area as 7,257 sq km.
3. HMDA's About page describes the earlier HMR as 70 mandals, 7 districts and 1,059 villages in one paragraph, while also stating that the 2008 declaration included 849 villages in another.
4. HMDA's homepage and About page therefore do not present a fully consistent village count history.

**Decision:** Record 7,257 sq km as HMDA's currently stated 2008 area, but do not accept it as an independently reproduced GIS area until the complete 2008 schedule, municipal areas, village polygons and area measurement method are reconciled. The GO's approximate 7,100 sq km wording must be retained in the evidence log.

## 2025 boundary — legal source

G.O.Ms.No.68 dated 12-03-2025:
- Excludes 36 revenue villages from the previous HMR for the proposed Future City Development Authority (Notification-I).
- Declares the HMR covering 1,355 revenue villages in 104 mandals across 11 districts, area about 10,472.723 sq km (Notification-II).
- The order says it supersedes earlier orders declaring HMR.
- The village schedule is legal evidence of membership; it is not itself a polygon. A village-boundary GIS layer must be joined to the schedule using a verified village/mandal/district crosswalk.

The G.O. PDF is linked from HMDA/BuildNow and a mirrored indexed copy is available. Prefer the government-hosted HMDA copy for archival acquisition.

## TGRAC GIS service — what is and is not established

Public service catalogue:
`https://tgrac.telangana.gov.in/arcgis/rest/services/TCUR_Folder/TCUR_Telangana_Core_Urban_Region_V2/MapServer`

Candidate layers:
- 45 GHMC Boundary
- 48 Wards Municipality (municipality/ward-related layer; inspect fields and feature count)
- 51 Regional Ring Road — 8,589 sq km reference polygon
- 52 HMDA Boundary (candidate; vintage not established)
- 55 Ward Boundary (separate ward polygon layer)

Important:
- Layer 51 is NOT the 2025 notified HMR polygon; its stated area is 8,589 sq km.
- Layer 52 is labelled HMDA Boundary but its service metadata alone does not establish whether it represents the 2008 boundary, the post-2013/current HMDA boundary, or another vintage.
- Layer 55 is explicitly named Ward Boundary. Layer 48 is named Wards Municipality but should not be treated as the authoritative GHMC ward layer until its attributes and feature count are inspected.
- The TGRAC service is a valuable candidate geometry source, not a legal notification.

## Acquisition limitation in this execution

The web research environment successfully inspected the official documents and REST metadata, but the file execution environment had no outbound DNS/network access when attempting to download the REST geometries and PDFs. Therefore this package does NOT contain fabricated polygons or claim that the boundary geometry has been downloaded.

Use the included script on a local computer with internet access. Save the official PDFs manually from the government URLs if automated download is blocked.

## Required acceptance tests

### 2008
1. Download official G.O.Ms.No.570 PDF and all schedule pages.
2. Extract schedule entries and reconcile municipal areas and village lists.
3. Obtain authoritative village/municipal polygon geometry matching the 2008 administrative vintage.
4. Dissolve selected units and compare computed area with the official statements (about 7,100 in GO text; 7,257 on current HMDA site).
5. Record the source of each difference. Do not force the geometry to match a target by buffering or scaling.

### 2025
1. Download official G.O.Ms.No.68 PDF and Notification-I/II pages.
2. Extract all 1,355 village entries and the 36 excluded entries.
3. Obtain official revenue-village polygons and a current district/mandal/village code crosswalk.
4. Join by stable codes where available; name-only matching requires manual review.
5. Dissolve the 1,355 included village polygons.
6. Confirm the 36 excluded villages are absent.
7. Compare area to 10,472.723 sq km and investigate residuals.

### GHMC / wards
1. Download TGRAC layers 45 and 55, and inspect layer 48 separately.
2. Record feature count, fields, geometry validity, CRS, service date and attribute names.
3. Confirm current ward/municipal configuration against the latest government notification and GHMC records.
4. Preserve each administrative vintage as a separate layer.

## CRS and grid rule

- Source/exchange CRS: EPSG:4326 where available.
- Measurement CRS: EPSG:32644 (UTM zone 44N), after checking source CRS.
- Generate 500 m primary and 1 km sensitivity grids only after the boundary is legally and geometrically accepted.
- Stable grid IDs must be tied to a named boundary vintage; never reuse 2008 grid IDs for 2025 HMR.

## Deliverables still outstanding

- `HMDA_2008_FIXED.gpkg` — not yet certified.
- `HMR_2025_NOTIFIED.gpkg` — not yet certified.
- `GHMC_BOUNDARY_<vintage>.gpkg`.
- `GHMC_WARDS_<vintage>.gpkg`.
- 500 m and 1 km grids.
- Boundary reconciliation report with area and topology results.

## Official and technical sources

See `metadata/boundary_sources.csv` and `metadata/tgrac_layer_register.csv`.

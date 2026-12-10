# Phase 1D — Boundary reconciliation, certification gates and geospatial release

Phase 1D is the controlled hand-off from candidate data layers (Phases 1–1C) to an auditable research geodatabase. It does not claim that official boundary polygons have already been downloaded or certified. It provides repeatable acquisition, Gazette-schedule matching, geometry QA, release manifests, PostGIS loading and Apache Sedona validation.

## Non-negotiable boundary policy

1. Keep three geographic frames distinct: HMDA 2008 historical frame, HMR 2025 expanded planning frame, and GHMC urban core/ward frame.
2. Gazette village schedules are the authority for the two metropolitan legal frames. Candidate GIS service polygons are evidence inputs, not legal authority.
3. Match by official village code where available. Name matching is a fallback requiring explicit alias review; do not silently normalise away ambiguous duplicates.
4. Never infer missing Gazette rows, fill gaps with a similarly named polygon, or promote the TGRAC HMDA candidate by its layer title.
5. The 36 villages transcribed from Notification-I of G.O.Ms.No.68 must be checked by official village code. Their names are a review list, not a substitute for the notification.
6. Certification requires a complete schedule, zero unmatched/duplicate rows, valid polygon geometry, recorded source lineage, independent human review and an explicit sign-off record.

## Environment

```bash
python -m pip install -r phase1d/requirements-phase1d.txt
```

## A. Download candidate administrative geometry

Run from project root on an internet-enabled computer:

```bash
python phase1d/src/download_arcgis_layers.py --layers tgrac_village_gwp tgrac_mandal_gwp tgiic_village ghmc_wards_candidate ghmc_municipal_candidate
```

The downloader saves raw Esri JSON, GeoJSON in EPSG:4326, service metadata, feature counts and SHA-256 checksums. It does not assert that a candidate service is legally authoritative.

## B. Complete Gazette schedules

Copy the Phase 1B templates and fill the complete schedules from the official G.O. schedules. Preserve page/notification provenance and populate `village_code` whenever the Gazette or an authoritative crosswalk provides it:

- `phase1b/config/hmda_2008_village_schedule_TEMPLATE.csv`
- `phase1b/config/hmr_2025_village_schedule_TEMPLATE.csv`

Save completed files as `hmda_2008_village_schedule.csv` and `hmr_2025_village_schedule.csv` in `phase1d/config/`. Template rows marked `TEMPLATE_ONLY` are rejected.

## C. Reconcile schedules to polygons

```bash
python phase1d/src/reconcile_village_schedules.py --frame hmda2008 --schedule phase1d/config/hmda_2008_village_schedule.csv --polygons phase1b/data/raw/boundaries/tgrac_village_gwp.geojson
python phase1d/src/reconcile_village_schedules.py --frame hmr2025 --schedule phase1d/config/hmr_2025_village_schedule.csv --polygons phase1b/data/raw/boundaries/tgrac_village_gwp.geojson --excluded phase1b/config/hmr_2025_excluded_36.csv
```

The tool writes selected village polygons, a row-level match audit and a JSON report. It fails closed on missing rows, duplicate identifiers, duplicate source keys or an excluded village appearing in the selected HMR schedule. Where code fields are unavailable, supply an explicit reviewed field mapping and alias table; do not rely on guessed field names.

## D. Geometry QA and sign-off

```bash
python phase1d/src/qa_boundary_release.py --frame hmda2008 --polygons phase1d/data/processed/hmda2008_selected_villages.gpkg --report phase1d/data/reports/hmda2008_geometry_qa.json
python phase1d/src/qa_boundary_release.py --frame hmr2025 --polygons phase1d/data/processed/hmr2025_selected_villages.gpkg --report phase1d/data/reports/hmr2025_geometry_qa.json
```

QA reports geometry validity, CRS, projected area, bounds, feature counts, overlap diagnostics and source checksums. Area is a diagnostic, not a license to force-fit a polygon to a published headline area. A machine-generated pass is not legal certification. Record the reviewer, date, evidence reviewed and decision in `phase1d/config/human_signoff_TEMPLATE.csv` before any boundary is labelled certified.

## E. Build the release manifest and checksums

```bash
python phase1d/src/build_release_manifest.py --root . --output phase1d/data/reports/phase1d_release_manifest.json
```

## F. Database and Sedona

Apply `phase1d/sql/002_phase1d_release.sql` after the Phase 1C schema. Load certified/reviewed outputs only after checking the release manifest. Sedona validation code is in `phase1d/src/sedona_release_qa.py`; run it in a compatible Spark + Apache Sedona environment.

## Status at package creation

- Phase 1C Metro Stations GeoPackage is carried forward as an already standardised point layer.
- No official boundary geometry is asserted to have been acquired by this package build.
- Gazette schedule templates remain templates until completed from the full official notifications.
- PostGIS and Sedona are integration-ready; no live database or Spark cluster is claimed to have been run here.

See `docs/PHASE1D_EXECUTION_AND_GOVERNANCE.md` for release gates and limitations.

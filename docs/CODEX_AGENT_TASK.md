# Codex Agent — implementation instructions

You are working in `Potencial-tech/Hyderabad-GeoSpatial-Urban-Planning-2000-2026`.

1. Read `README.md`, `docs/ANALYSIS_PROTOCOL.md`, `docs/RESEARCH_IMPLEMENTATION_ROADMAP.md`, `docs/PHASE_STATUS.md` and all phase package READMEs before editing.
2. Preserve source provenance and existing scripts. Do not fabricate Census records, TGRAC layers, satellite observations, traffic data, boundary certification or model results.
3. Inspect all actual local files under `raw/`; run `python scripts/audit_project.py` and classify each as passed, warning, failed or not acquired.
4. Finish boundary certification first. Reconcile the official 2008 HMDA and 2025 HMR schedules to source village geometry. Produce distinct certified polygons only after all mandatory checks pass. Do not infer a boundary from a bounding box or a similarly named GIS layer.
5. Acquire public Landsat and Sentinel-2 scene metadata for the certified AOI; select seasonal, cloud-screened scenes. Download only selected COG assets and include QA bands and metadata. Support resumable download and retry/backoff.
6. Obtain Census 2001/2011 PCA and DCHB files and construct a documented administrative crosswalk. Do not join on village names alone.
7. Obtain TGRAC LULC 2005–06 and 2011–12 datasets and legends; if not downloadable, prepare a formal data request and mark as blocked.
8. Create tests for raster/vector/tabular audits and run CI. Ensure paths work on Windows and Linux.
9. Implement analysis only after the relevant QA gates. Do not test H2/H6/H7 without the specified observed traffic, mode-share and capacity data.
10. Commit scripts, documentation and metadata only. Large/licensed source datasets, credentials and confidential agency data must remain out of Git unless a licence and storage strategy explicitly allow it.
11. Report exact changed files, checks run, actual downloaded data and unresolved blockers. Never call an unexecuted operation complete.

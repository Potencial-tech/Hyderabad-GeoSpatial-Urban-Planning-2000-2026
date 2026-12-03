# Hyderabad GeoSpatial Urban Planning 2000–2026

Local, reproducible research workspace for the empirical study:

**An Integrated Geo-Spatial Framework for Urban Design, Planning and Metropolitan Management: An Empirical Assessment of Hyderabad Metropolitan Region, Telangana, India (2000–2026).**

## Research design
- Historical period: 2000–2026 (2026 is year-to-date; do not present it as a complete calendar year).
- Scenario horizons: 2030, 2040 and 2047.
- Six dimensions: land use/urban morphology; mobility/transport; environment/climate resilience; infrastructure capacity; social/spatial equity; governance/planning.
- Exchange CRS: EPSG:4326. Metric analysis CRS: EPSG:32644.
- Primary historical footprint: certified HMDA 2008 boundary. Expanded geography: separately certified 2025 HMR boundary.

## Repository contents
- `phase0_1_1/`, `phase0_1_2/`, `phase0_1_3/`: boundary source discovery, reconstruction and validation workflows.
- `phase0_2/`, `phase0_2_1/`: historical data registers, acquisition scripts and QA resources.
- `raw/`: user-acquired source data, excluded from Git by default.
- `interim/`, `processed/`: intermediate and derived data, excluded from Git.
- `scripts/`: local acquisition preflight, inventory, audits and analysis entry points.
- `notebooks/`: research notebooks.
- `outputs/`: maps, figures, tables and reports, excluded from Git by default.
- `metadata/`: manifests, audit logs and provenance.

## Setup (Windows PowerShell)
```powershell
cd Hyderabad_Final_Local_Analysis_Package
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
```

If PowerShell blocks activation, use Command Prompt:
```bat
.venv\Scripts\activate.bat
```

## First run
1. Unzip the package.
2. Install requirements.
3. Place original datasets in their matching `raw/` folders. Do not rename original source files; use descriptive subfolders and maintain source provenance.
4. Complete the Gazette schedules in `phase0_1_3/templates/` and run the boundary reconstruction workflow. The boundary package is a workflow/template, not a certified polygon.
5. Run preflight and inventory:
```bash
python scripts/run_analysis.py --preflight
python scripts/audit_project.py
```
6. Review `metadata/analysis_preflight.json`, `metadata/file_inventory_sha256.csv` and `metadata/qa_summary.json`.
7. Only after the certified boundary and data QA gates pass, implement the spatial analysis described in `docs/ANALYSIS_PROTOCOL.md`.

## Landsat catalogue
After certified 2008 boundary is created as `raw/boundaries/HMDA_2008_CERTIFIED.geojson`:
```bash
python scripts/build_landsat_catalog.py --aoi raw/boundaries/HMDA_2008_CERTIFIED.geojson --start 2000-01-01 --end 2026-12-03 --cloud-max 70
```
The catalogue step discovers and records scenes; it does not download all large raster assets automatically. Inspect scene IDs, season, cloud cover, sensor and asset keys before downloading. Use a scene-composite strategy to control storage and comparability.

The boundary gate is tracked in metadata/boundary_certification.json. Spatial analysis and satellite catalog searches require both certified boundary versions, the named GeoJSON files, and every mandatory schedule, geometry, exclusion, and area check marked complete. Candidate layers and a convenient file name do not certify a boundary.

The full project audit records file-level results in metadata/file_inventory_sha256.csv, expected raw-folder statuses in metadata/raw_data_audit.csv, and counts in metadata/qa_summary.json. Empty source folders are reported as NOT_ACQUIRED; placeholders are not counted as data.

## QA and analysis commands
```bash
python scripts/audit_project.py --quick
python scripts/audit_project.py
python scripts/run_analysis.py --preflight
```
The analysis script intentionally does not create indices or claim results until band mapping, scale/offset, masks, scene manifests and certified AOI are supplied. Follow `docs/ANALYSIS_PROTOCOL.md`.

## Dataset folders
| Folder | Contents |
|---|---|
| `raw/landsat/` | Landsat Collection 2 Level-2 scenes, QA and metadata |
| `raw/census2001/` | Official 2001 PCA and related tables |
| `raw/census2011/` | Official 2011 PCA, DCHB and related tables |
| `raw/tgrac_lulc/` | TGRAC 2005–06 and 2011–12 LULC with legend |
| `raw/ghsl/` | GHSL GHS-POP and GHS-BUILT-S products |
| `raw/sentinel2/` | Sentinel-2 L2A imagery and scene metadata |
| `raw/climate/` | IMD and ERA5-Land source files kept separately |
| `raw/osm/` | Dated OSM extracts and metadata |
| `raw/agency/` | Traffic, water, sewerage, drainage and infrastructure records |
| `raw/boundaries/` | Certified boundary polygons and evidence manifests |

## Data handling and Git policy
Large source files, credentials and derived raster/vector datasets are not committed. Git tracks scripts, protocols, schemas and non-sensitive metadata. Preserve source licences and attribution. Never put CDS credentials, access tokens or personal data in the repository. Use Git LFS or controlled external storage only where the data licence permits and the project explicitly needs versioned large data.

## Current completion caveat
This working copy has six official Census files for Hyderabad and Rangareddy in ignored raw folders; this is partial coverage and is not committed to Git. Official 2008 and 2025 boundary orders and TGRAC candidate layers were acquired and inventoried locally, but extracted schedules remain unreviewed and neither boundary is certified. Satellite scenes, TGRAC LULC geodata, GHSL, climate, mobility and agency records are not present. The only empirical result currently reproduced is a 2011 district-level Census profile for Hyderabad and Rangareddy. See [phase status](docs/PHASE_STATUS.md) and the [evidence-limited research draft](manuscript/Hyderabad_Geospatial_Research_Draft.md).

## Cross-platform checks
The GitHub Actions workflow installs the requirements after setting up Python, then compiles Python files, runs unit tests, runs the data-independent preflight, and performs a quick audit on both Ubuntu and Windows. A successful preflight means code-health checks ran; it can and should report `data_gate: BLOCKED` while empirical sources or certified boundaries are missing. To run the same checks locally, use the commands in `.github/workflows/ci.yml` from an environment with `requirements.txt` installed.

## Limited descriptive analysis
To reproduce the supported 2011 Census district-total profile from the locally acquired PCA workbooks:
```bash
python scripts/inspect_census_sources.py
python scripts/analyze_census_2011_district_totals.py --run
```
The analysis validates internal count identities and writes a CSV, figure and run record under `outputs/`. The outputs are ignored by Git. They describe the 2011 Census districts only and are not an HMDA/HMR estimate or a time-series comparison.

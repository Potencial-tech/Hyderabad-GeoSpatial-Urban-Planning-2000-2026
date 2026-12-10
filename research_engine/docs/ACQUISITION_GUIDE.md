# Hyderabad GeoData Acquisition Engine — Phase 1

## What this package does
- Curates a source register with direct GeoJSON download URLs for 18 Hyderabad layers listed in the Lakeer Open GIS repository.
- Catalogues additional official, research, climate, satellite, elevation and cloud-native geodata sources.
- Downloads only rows explicitly marked `direct_https` and `GeoJSON`.
- Checks JSON readability, SHA-256, feature count, CRS, geometry type, null/empty/invalid geometries and spatial bounds.
- Writes machine-readable run reports and logs.

## Important execution boundary
This package was assembled and its catalogue schema audited in this environment. The runtime used to create the package had no direct outbound internet access for bulk downloads. One Lakeer GeoJSON (metro stations) was retrieved through the connected GitHub repository and validated locally: 25 point features, EPSG:4326, zero null/empty/invalid geometries. Its source vintage and completeness remain unverified. The other direct-download rows are catalogued but still pending local acquisition.

## Install
Python 3.10+ recommended.

```bash
python -m venv .venv
# Linux/macOS
source .venv/bin/activate
# Windows PowerShell
# .venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

## Run
```bash
python src/audit_catalog.py
python src/acquire.py --download
python src/acquire.py --validate
# Select specific IDs
python src/acquire.py --download --ids HYD-LKR-002 HYD-LKR-003 HYD-LKR-004
```
Files go to `data/raw/lakeer/`; QA report goes to `data/reports/phase1_run_report.json`.

## Data interpretation cautions
1. Lakeer is a curated aggregation. Its repository says its layers originate from a mixture of government portals, OSM and geocoding. The Data Tracker currently exposes only a few populated rows in the fetched CSV; do not assume every layer has complete item-level attribution.
2. Historical vintage, positional accuracy, classification method and completeness must be independently established before analysis.
3. OSM-derived layers are subject to ODbL attribution/share-alike obligations. Preserve upstream attribution and source lineage.
4. Current transport layers do not reconstruct the 2000–2026 historical road network. Use them only for a current snapshot unless historical extracts are separately acquired.
5. Traffic choke points are not traffic counts, speeds, travel times, or origin-destination matrices. They cannot alone support congestion causal claims.
6. 2017/2018 water quality and noise layers are historical snapshots, not present-day monitoring.
7. ERA5-Land (~0.1°) is regional climate context, not neighbourhood heat. Use Landsat/ECOSTRESS LST and local observations for spatially detailed urban heat.
8. GHSL population/built-up epochs are modelled products; distinguish observed-based years from interpolated/extrapolated epochs.
9. Google Maps/Photorealistic 3D Tiles are for visualisation under Google Maps Platform terms. Do not scrape, digitise or derive independent GIS datasets from Google tiles.
10. Do not compare area totals across the 2008 and 2025 boundaries as if they were a consistent time series.

## Boundary policy
The longitudinal analysis must use a single fixed and verified polygon (recommended: 2008 HMDA jurisdiction). The 2025 expanded HMR polygon is a separate contemporary planning frame. GHMC is a nested urban-core reporting unit. The values in `config/boundary_policy.json` are reported reference areas and legal-order references, not a substitute for the official GIS geometry.

## Phase 1 acceptance criteria
- [ ] Official HMDA 2008 boundary GIS file obtained and its G.O. schedule cross-checked.
- [ ] Official expanded HMR 2025 boundary GIS file obtained and village/mandal schedule cross-checked.
- [ ] GHMC boundary and ward vintage obtained.
- [ ] All downloaded files have source URL, retrieval timestamp, checksum and licence note.
- [ ] All vector files have readable CRS and geometry QA report.
- [ ] Each layer's spatial extent is tested against the approved boundary, not a placeholder bbox.
- [ ] Duplicate layers and duplicate features are documented; no destructive deduplication.
- [ ] Data gaps and access requests are logged.

## Next
Phase 2 should create boundary-locked extracts (GeoPackage + GeoParquet), a spatially enabled PostGIS/Sedona staging layer, temporal provenance tables and raster STAC manifests.

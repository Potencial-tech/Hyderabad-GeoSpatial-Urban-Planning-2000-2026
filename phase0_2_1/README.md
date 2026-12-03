# Hyderabad HMR — Phase 0.2.1 Acquisition Kit

## Important status
This kit is an executable acquisition workflow, not a claim that source datasets have already been downloaded. The current execution container has no outbound DNS/network access, so binary downloads cannot be performed in this session. No source data are fabricated or marked acquired. Run this kit on an internet-enabled workstation or cloud notebook.

## AOI warning
The official 2008 and expanded 2025 HMR polygons have not yet been certified. The script uses a deliberately broad **provisional search bounding box** around metropolitan Hyderabad (76.8, 16.3, 78.8, 18.3; WGS84) only to identify candidate satellite scenes. This is not an HMR boundary and must not be used for final clipping, area calculations, grids or inference. Replace it with the certified boundary GeoJSON when Phase 0.1 is complete.

## What is automated
- Searches public Microsoft Planetary Computer STAC for Landsat Collection 2 Level-2 and Sentinel-2 L2A items intersecting the provisional AOI and date ranges.
- Saves item metadata manifests and can optionally download selected assets.
- Downloads an OSM road extract through the Overpass API for the provisional AOI (rate limits apply).
- Audits all downloaded files with SHA-256 checksums, size, extension and file inventory.

## What requires portal/account/manual acquisition
- Census 2001/2011: download PCA, household/housing, education and worker tables from the official Census tables portal. Preserve original Excel/CSV files and source URLs.
- TGRAC LULC 2005-06 and 2011-12: request the 1:50,000 state/district geodatabase and metadata from TGRAC/NRSC. Catalogue listing is not equivalent to an open download.
- GHSL: use the official download wizard/direct-download portal to select GHS-POP and GHS-BUILT-S R2023A, required epochs, resolution and CRS.
- IMD rainfall: official 0.25° daily archive is 1901-2024 in the IMD page; 2025-26 must be separately sourced/verified. IMDWeb supports AOI polygon upload and CSV output. IMD terms restrict commercial reproduction without permission.
- ERA5-Land: requires Copernicus Climate Data Store account/API credentials; do not put credentials in this package or commit them to Git.
- Agency records: submit formal requests for traffic counts/speeds/OD, water supply, sewerage, drainage, treatment capacity and service coverage.

## Install
Python 3.10+ recommended.

```bash
python -m venv .venv
# Windows: .venv\\Scripts\\activate
# Linux/macOS: source .venv/bin/activate
pip install -r requirements.txt
```

## Run

Search satellite catalogue and write metadata only:
```bash
python scripts/acquire_public.py --collections landsat-c2-l2 sentinel-2-l2a --start 2000-01-01 --end 2026-12-03 --max-items 300
```

Download only selected preview/analysis assets (large; inspect manifest first):
```bash
python scripts/acquire_public.py --collections landsat-c2-l2 sentinel-2-l2a --start 2000-01-01 --end 2026-12-03 --max-items 300 --download-assets visual
```

Acquire current OSM road network from Overpass:
```bash
python scripts/acquire_osm.py
```

Create file inventory and checksums:
```bash
python scripts/audit_files.py
```

Use a certified HMR boundary when available:
```bash
python scripts/acquire_public.py --aoi path/to/HMR_2008_certified.geojson --collections landsat-c2-l2 --start 2000-01-01 --end 2026-12-03
```

## Data integrity and interpretation
- Do not mosaic or compare scenes before checking sensor, acquisition date, cloud cover, processing level, scale/offset and QA_PIXEL masks.
- Landsat thermal band/ST products have sensor-specific characteristics; do not mix raw DN and scaled surface temperature.
- Sentinel-2 has no thermal band; use it for optical land-cover validation, not LST.
- Census administrative units changed over time. Retain original codes/names and create a documented crosswalk; do not assume present-day district boundaries equal 2001/2011 units.
- GHSL is a modelled harmonised product, not an official Census count.
- OSM is volunteered geographic information. Current OSM cannot represent historical road-network conditions; historical claims require dated extracts/replication sources.
- IMD 0.25° rainfall is coarse for within-city spatial inference. Use as regional climate context, not neighbourhood rainfall.
- Traffic/infrastructure hypotheses cannot be tested from facility points alone. Require counts, speeds, capacities, utilisation and service reliability.

## Official sources
- USGS Landsat STAC: https://www.usgs.gov/landsat-missions/spatiotemporal-asset-catalog-stac
- Landsat STAC API: https://landsatlook.usgs.gov/stac-server/api.html
- Planetary Computer docs: https://planetarycomputer.microsoft.com/docs/
- Census tables: https://censusindia.mha.gov.in/census.website/en/data/census-tables
- Census Population Finder: https://censusindia.mha.gov.in/census.website/en/data/population-finder
- TGRAC LULC catalogue: https://www.tgrac.telangana.gov.in/trac/landuse-datasets.php
- GHSL downloads: https://human-settlement.emergency.copernicus.eu/download.php
- GHSL wizard: https://human-settlement.emergency.copernicus.eu/downloadWizard.php
- IMD rainfall archive: https://imdpune.gov.in/cmpg/Griddata/Rainfall_25_NetCDF.html
- IMDWeb AOI download: https://imdweb.lwcc.in/
- ERA5-Land: https://cds.climate.copernicus.eu/datasets/reanalysis-era5-land
- OSM India extract: https://download.geofabrik.de/asia/india/index.html

## Expected outputs
- `metadata/stac_items.jsonl`: scene metadata and asset hrefs
- `raw/landsat/`, `raw/sentinel2/`: downloaded assets if requested
- `raw/osm/`: Overpass GeoJSON
- `logs/acquisition_log.csv`: acquisition events
- `metadata/file_inventory_sha256.csv`: file-level inventory

A dataset passes file-level QA only after files exist and the audit scripts have inspected them. This kit does not certify the HMR boundary.

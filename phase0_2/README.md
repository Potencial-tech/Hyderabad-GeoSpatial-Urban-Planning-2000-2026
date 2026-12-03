# Hyderabad HMR Research — Phase 0.2: Historical Dataset Acquisition & Data Quality Audit

**Study:** Hyderabad Metropolitan Region, 2000–2026; scenarios to 2030/2040/2047.

## Status and scope
This package establishes the acquisition register, provenance rules, QA protocol, and reproducible local audit scripts. It does **not** claim that source datasets have been downloaded, harmonised, or passed QA. Actual acquisition requires network access and, for some datasets, portal credentials, licences, or agency requests. Do not proceed to modelling until the Phase 0.1 boundary version is certified.

## Priority acquisition sequence
1. Satellite observations: Landsat Collection 2 Level-2 (2000–2026); Sentinel-2 L2A (2015–2026).
2. Historical built-up/population: GHSL epochs and Census 2001/2011 tables; keep observed census counts distinct from gridded modelled estimates.
3. Land use/land cover: TGRAC/NRSC national LULC cycles (including 2005–06 and 2011–12 where available); record mapping scale and classification scheme.
4. Roads and mobility: OSM extracts and dated archived networks; traffic counts/speeds/OD/ridership require agency data or primary collection.
5. Environment: IMD rainfall, ERA5-Land, satellite-derived LST/vegetation/water, lake/wetland inventories and drainage/flood records.
6. Infrastructure and equity: GHMC/HMWSSB/TGSPDCL/TSRTC/HMDA facility and service data; point proximity is not capacity or service quality.

## Directory convention
`data/raw/<theme>/<provider>/<dataset>/<vintage>/` (immutable source files)
`data/interim/` (cleaned/reprojected/intermediate)
`data/processed/` (analysis-ready)
`metadata/` (source register, manifests, QA results)

Never overwrite raw files. Record retrieval timestamp, URL, licence, checksum (SHA-256), source vintage, spatial coverage, temporal coverage, CRS, resolution/scale, processing history, and boundary version.

## Run
```bash
python -m pip install -r requirements.txt
python scripts/inventory_and_hash.py --root data/raw --out metadata/file_inventory.csv
python scripts/audit_raster.py --input data/raw/path/to/raster.tif --out metadata/raster_qa.json
python scripts/audit_vector.py --input data/raw/path/to/vector.gpkg --out metadata/vector_qa.json
```

Raster/vector scripts require rasterio/geopandas/shapely. The inventory script uses only Python standard library.

## Hard QA gates
- Boundary: use certified Phase 0.1 2008 constant footprint for temporal comparisons; separately report 2025 expanded HMR.
- Raster: inspect CRS, pixel size, nodata, dimensions, extent, band count, valid-data fraction, and date metadata. Never compare raw digital numbers across sensors.
- Vector: inspect CRS, geometry validity, duplicates, null identifiers, feature counts, spatial coverage and schema drift.
- Census: preserve official geography/vintage and codes; do not splice post-2011 district reorganisations into a false 2001 series.
- Time series: document missing years, seasonality, cloud masking, sensor transitions and incomplete 2026 coverage.
- Mobility: distinguish network topology from observed traffic performance. OSM roads alone cannot establish congestion.
- Infrastructure: distinguish facility location, capacity, utilisation and reliability.

## Acceptance criteria
Every dataset must have: source ID; exact source URL; provider; licence/access status; reference date/period; coverage; CRS; resolution/scale; method; checksum; QA status; limitations; intended variables; and boundary compatibility. QA status is `NOT_ACQUIRED`, `PENDING`, `PASS`, `PASS_WITH_LIMITATIONS`, or `FAIL`.

## Key official discovery links
- Census tables (2001 and 2011): https://censusindia.gov.in/census.website/en/data/census-tables
- Census data overview and API: https://censusindia.gov.in/census.website/en/data
- Census 2011 village PCA catalogue: https://censusindia.gov.in/nada/index.php/catalog/42555
- Census Population Finder: https://censusindia.gov.in/census.website/en/data/population-finder
- TGRAC Land Use & Ecology datasets: https://www.tgrac.telangana.gov.in/trac/landuse-datasets.php
- USGS Landsat Collection 2: https://www.usgs.gov/landsat-missions/landsat-collection-2
- Copernicus Data Space: https://dataspace.copernicus.eu/
- GHSL: https://ghsl.jrc.ec.europa.eu/
- IMD data services: https://mausam.imd.gov.in/
- ERA5-Land: https://cds.climate.copernicus.eu/
- OpenStreetMap: https://www.openstreetmap.org/ and https://download.geofabrik.de/asia/india.html

## Known limitations
- 2001/2011 Census is the latest complete decennial census basis available in this workflow; 2026 population estimates must be labelled estimates and independently sourced/validated.
- TGRAC lists historical LULC products for 1985, 1995, 2005 and 2005–06/2011–12 cycles, but portal listing is not proof of downloadable machine-readable files or licensing. Verify actual files and metadata.
- Landsat/Sentinel products need consistent seasonal windows and QA masks; cloud cover and sensor transitions can bias change detection.
- Traffic, OD, public transport ridership, water/sewerage capacity, drainage and service-performance datasets remain agency-request/primary-data candidates unless actual files are obtained.

# Implementation roadmap and research gates

## Phase 0.1 — boundary certification
- Acquire official HMDA 2008 and HMR 2025 village membership schedules and geometries.
- Reconcile all scheduled villages against TGRAC geometry using stable codes, mandal and district; fuzzy matching is review-only.
- Record unmatched, duplicated, ambiguous and excluded records.
- Validate geometry, topology, CRS and area; keep original legal schedule and output boundary manifest.
- Generate separate 500 m and 1 km grids per certified boundary version; never share IDs between versions.

## Phase 0.2 — historical data acquisition and QA
- Landsat Collection 2 Level-2 imagery / scene metadata.
- Census 2001 and 2011 PCA, DCHB and relevant tables, with administrative crosswalk.
- TGRAC LULC 2005–06 and 2011–12 plus legend and accuracy report.
- GHSL population and built-up products with product release/epochs.
- Sentinel-2 L2A for recent optical validation.
- IMD rainfall and ERA5-Land climate fields.
- OSM road network; historical claims require dated snapshots or records.
- Agency records: traffic speeds/counts, transit, water, sewerage and drainage capacity.
- Run file-level QA and consolidate inventory/provenance.

## Phase 1 — harmonisation and derived indicators
- Harmonise spatial reference, resolution, pixel alignment and analytical grid.
- Construct seasonal composites and clear-observation coverage layers.
- Derive built-up, vegetation and water indices; classify land cover with spatially independent validation.
- Harmonise population data to a stable geography while retaining source units.
- Create transport network graph and accessible destinations only where source coverage supports it.
- Build heat, flood/environment, infrastructure and equity indicators with uncertainty and missingness flags.

## Phase 2 — empirical analysis
- Urban expansion: transition matrices, growth rates, edge expansion, infill/leapfrog and fragmentation metrics.
- Demography: population and density change, settlement hierarchy and spatial inequality.
- Environment: NDVI/NDBI/MNDWI/LST and green-blue connectivity; test spatial association with suitable spatial diagnostics.
- Transport: network accessibility and observed congestion where speed/count/delay data exist.
- Infrastructure: capacity and service coverage indicators where operational data exist.
- Equity: Gini/Theil or comparable measures only where denominator and geography are comparable.
- Spatial models: Moran's I, spatial regression and spatial cross-validation; document assumptions and residual diagnostics.

## Phase 3 — scenarios
- Define baseline, compact/transit-oriented, polycentric and green-blue protection scenarios.
- Model 2030, 2040 and 2047 as scenarios with transparent assumptions, not forecasts presented as certainty.
- Evaluate accessibility, land consumption, heat/green space, infrastructure load, equity and environmental trade-offs.

## Hypothesis evidence requirements
- H1 spatial heterogeneity: built-up and accessibility indicators with comparable geography.
- H2 density-congestion association: measured traffic speed/volume/delay; density alone insufficient.
- H3 imperviousness-LST association: comparable seasonal Landsat products and QA masks.
- H4 vegetation/water-LST association: NDVI/MNDWI or validated land-cover metrics and LST.
- H5 urban expansion-green/blue fragmentation: time-consistent land-cover maps and landscape metrics.
- H6 transit accessibility-private vehicle dependence: mode-share/travel survey/ridership evidence required.
- H7 infrastructure provision-service inequality: operational capacity/coverage/reliability, not proximity alone.
- H8 integrated scenarios-accessibility: transparent scenario model; interpret as scenario comparison, not historical causal proof.

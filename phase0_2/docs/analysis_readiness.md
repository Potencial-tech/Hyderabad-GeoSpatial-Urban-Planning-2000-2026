# Phase 0.2 exit criteria and analytical readiness

A dataset is eligible for analysis only after source and QA records are complete. Use `PASS_WITH_LIMITATIONS` where the dataset is useful but constrained; never silently promote it to `PASS`.

## Derived indicators and required inputs
- Built-up expansion: seasonally comparable Landsat/Sentinel composites; independent LULC/GHSL checks; fixed certified boundary.
- NDVI/NDBI/MNDWI: atmospherically corrected surface reflectance; cloud/shadow/snow masks; sensor-specific scaling and harmonisation.
- LST: Landsat Level-2 surface temperature with emissivity/QA caveats; do not treat it as near-surface air temperature.
- Population density: official Census 2001/2011 counts at native geography; GHSL only as a separate gridded/modelled series.
- Network accessibility: dated OSM/agency network, validated topology, destinations and a stated travel impedance; not a substitute for congestion observations.
- Congestion: observed link speeds/counts/queues/ridership or validated traffic model. If unavailable, H2 remains untested and is not replaced by a proxy.
- Flood exposure: DEM, drainage, rainfall, water bodies, historical flood records; susceptibility is not observed flood probability without calibration.
- Infrastructure equity: facility locations plus capacity/service coverage/utilisation; proximity-only results must be labelled potential access.

## Recommended temporal sampling
- Landsat: annual or 3-year seasonal composites (e.g. post-monsoon and pre-monsoon separately), with scene counts and valid-pixel fractions.
- Sentinel-2: annual seasonal composites from 2015 onward.
- Census: discrete 2001 and 2011 observations; no fabricated annual interpolation.
- LULC: preserve native map years and classification scheme; do not pretend sparse epochs are annual observations.
- 2026: label year-to-date and report exact last observation date.

## Boundary handling
All zonal summaries must record `boundary_version` (`HMDA_2008_CERTIFIED` or `HMR_2025_CERTIFIED`) and grid resolution. Do not compare values across changing footprints without an explicit areal crosswalk.

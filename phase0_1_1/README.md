# Phase 0.1.1 Boundary Acquisition Package

Read `PHASE_0_1_1_VALIDATION_REPORT.md` first.

## Important result
The official G.O. sources are identified and the legal village schedules can be reviewed. However, authoritative boundary polygons have NOT yet been downloaded and validated in this environment. Do not treat this ZIP as containing final GIS boundary layers.

## Run acquisition locally
```bash
python -m pip install requests geopandas pyogrio shapely
python scripts/fetch_tgrac_layers.py
python scripts/inspect_boundary.py data/raw/tgrac_52_hmda_boundary_candidate_vintage_unknown.geojson --name TGRAC_HMDA_CANDIDATE --expected-area-km2 7257
```
File names are created as printed by the script; confirm the exact name in `data/raw`.

## Official legal documents
- G.O.Ms.No.570: https://www.hmda.gov.in/wp-content/uploads/2020/07/OT8.pdf
- G.O.Ms.No.68: https://www.hmda.gov.in/wp-content/uploads/2020/07/HMDA-Expansion-GO-68.pdf
- HMDA current summary: https://www.hmda.gov.in/

## Caution
HMDA's public pages contain inconsistent descriptions of the historical 2008 village count and area wording. G.O.Ms.No.570 says "about 7,100 sq km" in its order text; HMDA's current homepage says 7,257 sq km. The schedule, municipal polygons and measurement method must be reconciled before accepting a 2008 boundary. For 2025, G.O.Ms.No.68 lists 1,355 villages, but a list of villages is not itself a polygon; join to authoritative village geometries using verified codes and names.

TGRAC layer 51 is the 8,589 sq km RRR reference polygon, not the notified 2025 HMR. TGRAC layer 52 is labelled HMDA Boundary but its vintage is unresolved. Layer 55 is the separately named Ward Boundary layer.

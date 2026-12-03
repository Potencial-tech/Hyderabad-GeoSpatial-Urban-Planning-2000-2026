# Hyderabad urban planning and geospatial research: evidence-limited draft

**Status:** Working draft for research development; not submission-ready. The current source inventory cannot support metropolitan spatial analysis, temporal change estimates, causal inference or future scenarios. Sections below distinguish verified observations from planned work and explicitly leave unsupported hypotheses untested.

## Abstract

This project is designed to examine urban change and planning conditions in Hyderabad across 2000–2026, with separate analytical footprints for the 2008 Hyderabad Metropolitan Development Authority (HMDA) area and the 2025 Hyderabad Metropolitan Region (HMR). The evidence assembled so far consists of official boundary orders, candidate-only Telangana State Remote Sensing Applications Centre (TGRAC) layers, and six locally held Census files for Hyderabad and Rangareddy districts. Neither planning boundary has passed schedule-to-geometry review and certification. A reproducible descriptive extraction from the published 2011 Primary Census Abstract (PCA) district-total rows reports populations of 3,943,323 for Hyderabad and 5,296,741 for Rangareddy. The corresponding age-seven-plus literacy rates are 83.25% and 75.87%, and total-population worker participation rates are 35.84% and 41.46%. These are district-level 2011 Census observations, not estimates for either planning region. No satellite, land-cover, climate, mobility, operational infrastructure, or complete boundary-based Census dataset is available for the proposed spatial analyses. The result is therefore a reproducible descriptive baseline and a documented data-readiness assessment; all spatial hypotheses remain untested.

**Keywords:** Hyderabad; urban planning; Census of India; boundary validation; geospatial data; evidence readiness

## 1. Introduction

Urban planning research needs stable definitions of the study area, dated observations and comparable spatial units. These requirements are especially important where administrative units, statutory planning boundaries and satellite-derived surfaces do not share the same vintage. This study is designed around two distinct geographies: the HMDA area associated with Government Order (GO) 570 of 2008 and the expanded HMR established through GO 68 of 2025. The two boundaries must be reconstructed independently from the governing schedules and appropriate source geometries.

The planned 2000–2026 research considers urban morphology and land use, mobility, environmental conditions, infrastructure, social equity and governance. The intended 2030, 2040 and 2047 comparisons are scenarios that require explicit assumptions; they are not observations or certain forecasts. The present draft reports only results that can be reproduced from acquired sources and identifies the data gates that prevent the wider analysis.

Prior studies have examined Hyderabad urban expansion with remote-sensing data, including a 2005–2016 analysis of urban sprawl and agricultural land and a multi-resolution assessment published in 2025 (Gumma et al., 2017; Deshmukh & Sai Krishna, 2025). This repository does not reproduce or extend those studies' measurements. Its contribution at this stage is to make the boundary, provenance and coverage requirements explicit and to provide a reproducible Census district-total baseline.

## 2. Research questions and hypotheses

The project roadmap proposes eight questions/hypotheses. The available data do not yet support their testing.

| ID | Proposed relationship | Minimum evidence required | Current status |
|---|---|---|---|
| H1 | Spatial heterogeneity in built-up growth and accessibility | Comparable built-up observations, destinations, network accessibility and stable spatial units | Blocked: no imagery/validated land-cover series; no certified boundary |
| H2 | Density and congestion association | Comparable density plus measured traffic speeds, volumes or delays | Blocked: no comparable spatial population surface or traffic observations |
| H3 | Imperviousness and land-surface temperature association | Comparable seasonal imagery, validated imperviousness and QA-masked surface temperature | Blocked: no Landsat scenes or derived products |
| H4 | Vegetation/water association with land-surface temperature | Comparable NDVI/MNDWI or validated land-cover measures and temperature | Blocked: no imagery or temperature products |
| H5 | Urban expansion and green/blue fragmentation | Time-consistent land-cover maps and landscape metrics | Blocked: no TGRAC LULC or validated land-cover maps |
| H6 | Transit accessibility and private-vehicle dependence | Transit accessibility plus mode share, travel survey or ridership | Blocked: no transit inventory or travel/mode data |
| H7 | Infrastructure provision and service inequality | Operational service capacity, coverage and reliability, with comparable population denominators | Blocked: no agency capacity or reliability data |
| H8 | Integrated planning scenarios and accessibility | Transparent scenario model with validated baseline and sensitivity analysis | Blocked: baseline spatial model and required input layers are unavailable |

No hypothesis is accepted or rejected in this draft. Correlation would not establish causality, and facility proximity alone would not measure infrastructure capacity.

## 3. Study design and data

### 3.1 Geography and boundary gate

The research design retains the 2008 HMDA and 2025 HMR footprints as separate versions. GO 570 (25 August 2008) and GO 68 (12 March 2025) were downloaded from government-hosted sources and hashed. Text extraction found 849 village rows in the 2008 order, and 1,355 included plus 36 excluded rows in the 2025 order. These machine-extracted rows have not been checked against every source page. The 2025 included schedule contains a duplicate normalized row and printed-serial anomalies.

Official TGRAC services were inventoried as possible geometry references. Exact normalized mandal-plus-village matching yielded 408 unique candidates among 849 2008 rows, and 371 unique candidates among 1,355 included 2025 rows. A further 440 and 980 rows, respectively, did not match exactly; one 2008 row and four 2025 rows were ambiguous. Name matching is not accepted as legal membership. The downloaded HMDA/ORR/GHMC village candidate also has one invalid geometry, 16 missing keys and one duplicated key. Service metadata do not establish legal vintage. Therefore neither boundary is certified, and no clipping, area-based inference or boundary-specific analysis is performed.

### 3.2 Census sources and analysis

The local source register contains six official files: 2001 District Census Handbooks and 2011 PCA/District Census Handbooks for Hyderabad and Rangareddy districts. The 2011 PCA workbooks are the source of the limited result below. They provide multiple administrative levels, including district totals, but only two districts are represented. There is no completed crosswalk to either planning boundary. The 2001 PDFs have not been transcribed into a comparable analytic table.

For each 2011 workbook, the script selects exactly one row with `Level = DISTRICT` and `TRU = Total`, checks district name and code, and validates five identities: male plus female equals total population; age 0–6 male plus female equals age 0–6 population; literate plus illiterate equals total population; workers plus non-workers equals total population; and main plus marginal workers equals total workers. Literacy rates use the population aged seven and above. Other shares use their stated total-population or worker denominators. The script records source-file hashes and does not interpolate or spatially allocate district totals.

### 3.3 Other planned sources

Planned data include Landsat Collection 2 surface reflectance and surface temperature, TGRAC LULC, GHSL, Sentinel-2, IMD and ERA5-Land climate data, dated road-network data, transit information and operational agency records. None is currently acquired for analysis. Landsat indices and temperature products require QA masks, scale factors, comparable seasonal windows and cross-sensor treatment as specified in the analysis protocol. Current OSM data alone would not support historical road-network claims.

## 4. Results

### 4.1 Reproducibility and source readiness

All six locally registered Census files match their SHA-256 records. Inspection produced 1,248 administrative-unit records and 188 variable-inventory records from the two 2011 PCA workbooks. These counts describe inspected workbook contents, not complete HMR coverage.

TGRAC TIS and TIS Query attribute services each returned 10,926 rows; LIS returned 10,912. Among 10,551 unique shared nonblank 2011 village-code values, TIS and TIS Query differed in the mandal field for 4,419 and the district field for 1,156. TIS and LIS also have incomplete normalized name-key overlap. These are attribute comparisons only; they identify a need for reconciliation and do not determine which layer is authoritative for a legal boundary.

### 4.2 2011 Census district totals

| 2011 Census district | Population | Households | Mean household size | Literacy, age 7+ | Worker participation, total population | SC share | ST share |
|---|---:|---:|---:|---:|---:|---:|---:|
| Hyderabad (code 536) | 3,943,323 | 849,051 | 4.64 | 83.25% | 35.84% | 6.29% | 1.24% |
| Rangareddy (code 537) | 5,296,741 | 1,235,341 | 4.29 | 75.87% | 41.46% | 12.31% | 4.13% |

These are direct published district-total counts and transparent ratios of those counts. They describe differently composed 2011 administrative districts. The table does not establish an urban-versus-rural difference, a temporal trend, or any HMDA/HMR population estimate. All five arithmetic checks passed for both districts. The reproducible output is generated locally by `scripts/analyze_census_2011_district_totals.py` from the locally acquired source workbooks; generated output files are excluded from Git.

## 5. Discussion

The present evidence supports a narrow conclusion: the repository can reproduce and internally check two 2011 Census district profiles, while its metropolitan boundaries and other empirical inputs remain insufficient for spatial analysis. The different district totals and ratios are descriptive and should not be interpreted as effects of urbanization or planning policy. The districts are not interchangeable with the two planning footprints.

The boundary comparisons reveal material reconciliation work. The 2008 order's approximate area wording, the roughly 7,257 km² candidate geometry area, incomplete exact name matching and invalid/missing candidate geometry keys prevent a defensible reconstruction. For 2025, OCR/text extraction quality, schedule row uniqueness, missing exact matches, absent geometry-vintage certification, and checks for 104 mandals, 11 districts and 36 exclusions all remain unresolved. A candidate layer's name or area similarity is not proof of legal equivalence.

The next research steps are to review each extracted schedule row against the order image, establish an explicit administrative crosswalk, identify source-vintage geometries, resolve unmatched and ambiguous villages with documented evidence, validate topology and area under a declared method, and obtain independent review before updating the boundary manifest. Only then should spatially targeted image catalogues and other data acquisitions proceed.

## 6. Limitations

1. Only Hyderabad and Rangareddy Census districts are represented in the local sources; the study-area coverage is incomplete.
2. Only the 2011 district total has been used for an analytic result. The 2001 source PDFs have not been transcribed or compared.
3. Neither planning boundary has been reconstructed and certified. Boundary candidate comparisons use names and attributes and are not a legal or spatial membership test.
4. There are no acquired Landsat/Sentinel observations, LULC maps, GHSL layers, climate series, historical roads, traffic measurements, transit mode-share records or operational infrastructure datasets.
5. No spatial model, significance test, prediction, scenario, causal estimate or uncertainty interval has been produced.
6. Source reuse terms for Census and TGRAC material were not established. Raw data remain local and Git-ignored; only provenance and QA metadata are tracked.

## 7. Conclusion

The project has a runnable cross-platform code-health workflow and a reproducible 2011 district-total extraction, but it does not yet have certified 2008/2025 boundaries or sufficient empirical coverage for the proposed metropolitan research. The reported figures are a descriptive starting point, not evidence for the spatial hypotheses. The manuscript should be expanded only after the boundary, coverage and source-specific QA gates pass.

## References

- Census of India. 2011. Primary Census Abstract, Hyderabad District (PCA2805), [official catalogue record](https://censusindia.gov.in/nada/index.php/catalog/6727).
- Census of India. 2011. Primary Census Abstract, Rangareddy District (PCA2806), [official catalogue record](https://censusindia.gov.in/nada/index.php/catalog/6728).
- Government of Andhra Pradesh. 2008. G.O.Ms.No.570, Municipal Administration and Urban Development Department, 25 August 2008. [Official HMDA-hosted document](https://www.hmda.gov.in/wp-content/uploads/2020/07/OT8.pdf).
- Government of Telangana. 2025. G.O.Ms.No.68, Municipal Administration and Urban Development Department, 12 March 2025. [Government-hosted document](https://tg-bn-website-assets.flowwlabs.tech/GOs-and-ACTs/G.O.Ms.No.68_HMDA_EXPANSION_GO_12-03-2025.pdf).
- Telangana State Remote Sensing Applications Centre. Tank Information System, [Village Boundary service](https://tgrac.telangana.gov.in/arcgis/rest/services/TIS_Folder/Tank_Information_System/MapServer/10); [HMDA/ORR/GHMC village candidate service](https://tgrac.telangana.gov.in/arcgis/rest/services/TIS_Folder/HMDA_ORR_GHMC_Water_Bodies/MapServer/9). Service layers are candidate references in this study, not certified boundary sources.
- Gumma, M. K., Mohammad, I., Nedumaran, S., Whitbread, A., & Lagerkvist, C. J. (2017). Urban Sprawl and Adverse Impacts on Agricultural Land: A Case Study on Hyderabad, India. *Remote Sensing, 9*(11), 1136. https://doi.org/10.3390/rs9111136.
- Deshmukh, T. A., & Sai Krishna, S. V. S. (2025). Spatiotemporal Assessment of Urban Expansion Using Multi-Resolution Remote Sensing: Evidence from Tier-I Urban Growth Centres and the Hyderabad region. *ISPRS Annals of the Photogrammetry, Remote Sensing and Spatial Information Sciences, X-5/W2-2025*, 157–163. https://doi.org/10.5194/isprs-annals-X-5-W2-2025-157-2025.
- U.S. Geological Survey. Landsat Collection 2 Level-2 product scale factors. [Official guidance](https://www.usgs.gov/faqs/how-do-i-use-scale-factor-landsat-level-2-science-products?qt-news_science_products=0). Consult product documentation when image analysis is implemented; no Landsat-derived result is reported here.

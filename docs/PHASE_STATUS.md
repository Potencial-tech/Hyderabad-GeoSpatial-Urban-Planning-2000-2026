# Phase status at package assembly — 3 December 2026

| Phase | Package/workflow status | Data/result status |
|---|---|---|
| 0 | Research/data audit workbook included | Desk-based source audit; not all sources verified at file level |
| 0.1 | Boundary source and reconstruction workflows included | 2008/2025 certified polygons and grids are not included; completion requires gazette schedules and geometries |
| 0.2 | Historical dataset register and QA scripts included | Six official Census PCA/DCHB files were acquired locally for Hyderabad and Rangareddy only; file integrity passed, but study-area coverage and the administrative crosswalk remain incomplete |
| 0.2.1 | Acquisition kit, STAC search, OSM fetch and file audit included | Landsat/Sentinel searches are gated on boundary certification. TGRAC LULC is not acquired; a request draft is prepared but not sent. Other raw source folders remain not acquired |
| Analysis | Preflight and protocol included | No empirical outputs are claimed or fabricated |

The screenshot provided shows these downloaded ZIP archives in `Downloads\Paper\Urban Planning and Design`:
- Hyderabad_Phase0_2_1_Acquisition_Kit
- Hyderabad_Phase0_2_1_Acquisition_and_Consolidated_QA
- Hyderabad_Phase0_2_Historical_Dataset_Acquisition_QA
- Hyderabad_Phase0_1_3_Boundary_Validation_GIS
- Hyderabad_Phase0_1_2_Village_Reconstruction
- Hyderabad_Phase0_1_1_Official_Boundary_Acquisition
- Hyderabad_Phase0_1_Boundary_Package
- Hyderabad_Phase0_Research_Data_Audit.xlsx

It confirms package downloads only. It does not show the packages extracted or underlying data acquired.

The six Census files acquired in this working copy are kept under the ignored raw/ folders and are not part of Git. See metadata/census_acquisition_log.csv for official catalogue/download URLs, local paths, retrieval date, rights notes, and SHA-256 values. The two-district acquisition is not a complete HMR Census dataset.

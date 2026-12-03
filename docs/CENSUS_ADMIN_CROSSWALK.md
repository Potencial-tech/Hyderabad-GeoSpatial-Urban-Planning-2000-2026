# Census administrative crosswalk

## Current status

Official 2001 and 2011 PCA/DCHB source files for Hyderabad and Rangareddy districts have been downloaded under raw/census2001/ and raw/census2011/. The source list and catalogue URLs are in metadata/census_acquisition_log.csv. This is partial geographic coverage; the additional legacy districts that intersect the certified HMDA/HMR schedules have not been determined. The crosswalk is therefore still a schema and review protocol only; it contains no inferred or fabricated village matches.

## Required matching procedure

1. Preserve each source file unchanged and record its source URL, table or volume, reference year, download date, and SHA-256.
2. Extract official administrative codes and names from each PCA/DCHB source. Keep district, sub-district/mandal, village, town, ward, rural/urban status, and unit type in separate fields.
3. Match first on stable official codes where the coding systems are comparable. Record code-system changes and source evidence.
4. For splits, mergers, renamed units, or changed boundaries, record a one-to-many or many-to-one relationship and its evidence. A name match alone is not accepted.
5. Review every non-exact match against official location-code directories and the relevant district handbook. Record reviewer, date, and evidence URL or page.
6. Do not combine town, village, ward, and enumeration-block units as if they were equivalent. Retain unmatched records.
7. Create a harmonized analytical unit only after review; keep all original identifiers in the crosswalk and all population counts attached to their original census geography.

The blank schema is metadata/census_admin_crosswalk_template.csv. Populate it only from acquired official records. A blank row is not evidence of a match.

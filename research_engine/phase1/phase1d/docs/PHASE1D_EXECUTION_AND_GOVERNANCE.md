# Phase 1D execution and governance protocol

## Purpose

Phase 1D moves the project from a collection of candidate source layers to a versioned, auditable spatial data release. It prioritises the legally defensible boundary frames required for all later 2000–2026 empirical comparisons.

## Geographic frame architecture

| Frame | Role | Rule |
|---|---|---|
| HMDA 2008 | Fixed historical metropolitan frame | Build only from the complete G.O.Ms.No.570 schedule and matched administrative polygons. |
| HMR 2025 | Expanded current planning frame | Build only from Notification-II to G.O.Ms.No.68; process Notification-I exclusions as a separate legal check. |
| GHMC | Nested urban core / ward analysis | Preserve ward vintage and scheme; do not assume ward polygons are contemporaneous with the 2008 or 2025 frame. |

The 2008 G.O. text describes an approximate area of 7,100 km², while HMDA's current information page reports 7,257 km² for its historical jurisdiction. The 2025 expanded HMR is reported as 10,472.723 km². These are contextual reference values, not geometry acceptance tolerances. Area discrepancies must be investigated, not mechanically corrected.

## Gazette and code reconciliation

- Store the exact legal schedule transcription and its source page/notification references.
- Preserve spelling as published. Put alternative spellings in a separate reviewed alias/crosswalk table; never overwrite source names.
- Use village codes only where the code system and vintage are known. Census 2011 codes, LGD codes and other administrative identifiers must not be assumed interchangeable.
- If schedules provide codes, the script requires complete code coverage and a unique code in the polygon source. If codes are unavailable, exact normalized district + mandal + village matching is permitted only as a provisional match and requires manual review.
- The 36 excluded village list in Phase 1B was transcribed from Notification-I. The script's name overlap check is a screening check, not a definitive legal determination; resolve all 36 against authoritative codes and notification text.

## Geometry QA

1. Confirm source CRS from service metadata; never assign a CRS merely to make a file load.
2. Preserve the source file and record its checksum.
3. Reject null/empty geometry. Record invalid geometries; any repair must be a separately documented derivative.
4. Reproject to EPSG:32644 for metric area and overlap diagnostics; retain EPSG:4326 for exchange.
5. Check duplicate features, overlaps, gaps, slivers, multipart geometry and expected coverage.
6. Compare the selected-village union against published area figures as a diagnostic only. Do not buffer, clip or scale the legal frame to force an area match.
7. Produce a map for visual review against official notification schedules and administrative context.

## Human certification

Machine QA is not legal certification. For each legal frame, an independent reviewer must inspect the notification, complete schedule, code crosswalk, geometry QA report and exceptions. Record name, role, date, decision, report path and signature/reference in `config/human_signoff_TEMPLATE.csv`. The sign-off validator checks that a record is complete; it cannot verify the authenticity of a signature or decide the legal meaning of an order.

## Data release

Each release should include:
- exact raw source files and service metadata;
- completed Gazette schedule and any explicit crosswalk;
- row-level match audit and unmatched report (which must be empty for approval);
- selected polygons and geometry QA report;
- human sign-off record;
- SHA-256 release manifest;
- software versions, command history and known limitations.

Suggested release labels: `candidate`, `matched`, `qa_pass`, `approved_for_research`. Never label a frame `certified` based solely on a successful script run.

## Research readiness gate

Only after both 2008 and 2025 frames are approved should the project freeze the spatial support for longitudinal analysis. Keep the GHMC wards as a separate layer with its own date/vintage. Every empirical table or map should name its geographic frame and boundary vintage. Where the study period crosses a boundary change, use the fixed 2008 frame for like-for-like change and present 2025 HMR separately as the current planning frame.

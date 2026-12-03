#!/usr/bin/env python3
"""Create exact-name candidate matches; never accept fuzzy matches or certify."""
from __future__ import annotations

import csv
import json
import re
import unicodedata
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path

import geopandas as gpd
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
SCHEDULE_DIR = ROOT / "interim" / "boundaries"
ATTRIBUTE_DIR = SCHEDULE_DIR / "tgrac_attributes"
TIS_HMDA_DIR = ROOT / "raw" / "boundaries" / "candidates" / "tis_hmda_orr_ghmc_villages"
OUTPUT_DIR = SCHEDULE_DIR
SUMMARY_PATH = ROOT / "metadata" / "boundary_schedule_candidate_match_summary.json"
ATTRIBUTE_COMPARISON_PATH = ROOT / "metadata" / "tgrac_village_attribute_comparison.json"


def norm(value) -> str:
    if value is None:
        return ""
    value = unicodedata.normalize("NFKD", str(value)).casefold()
    value = "".join(char for char in value if not unicodedata.combining(char))
    return re.sub(r"[^a-z0-9]", "", value)


def read_csv(path: Path) -> list[dict[str, str]]:
    if not path.is_file():
        raise FileNotFoundError(f"required local file is missing: {path}")
    with path.open("r", newline="", encoding="utf-8-sig") as stream:
        return list(csv.DictReader(stream))


def write_csv(path: Path, rows: list[dict]) -> None:
    if not rows:
        raise ValueError(f"no rows to write: {path}")
    with path.open("w", newline="", encoding="utf-8-sig") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def candidate_index(candidates: list[dict], mandal_field: str, village_field: str):
    index = defaultdict(list)
    for candidate in candidates:
        key = (norm(candidate.get(mandal_field)), norm(candidate.get(village_field)))
        if all(key):
            index[key].append(candidate)
    return index


def match_schedule(
    schedule_rows: list[dict[str, str]],
    candidates: list[dict],
    candidate_id_field: str,
    candidate_mandal_field: str,
    candidate_village_field: str,
    output_path: Path,
    schedule_district_field: str = "district",
    explicit_district_label_field: str = "explicit_district_label",
) -> dict:
    index = candidate_index(candidates, candidate_mandal_field, candidate_village_field)
    output = []
    for row in schedule_rows:
        mandal = row.get("mandal", "")
        village = row.get("village", "")
        key = (norm(mandal), norm(village))
        matches = index.get(key, []) if all(key) else []
        if not all(key):
            status = "EXTRACTION_REVIEW_REQUIRED"
        elif len(matches) == 0:
            status = "NO_EXACT_MANDAL_VILLAGE_CANDIDATE"
        elif len(matches) == 1:
            status = "EXACT_PAIR_UNIQUE_CANDIDATE"
        else:
            status = "AMBIGUOUS_EXACT_MANDAL_VILLAGE_PAIR"

        unique = matches[0] if len(matches) == 1 else {}
        schedule_district = row.get(schedule_district_field, "")
        explicit_label = row.get(explicit_district_label_field, "")
        candidate_district = unique.get("DISTRICT_NAME", unique.get("Dist_Name", ""))
        district_label_comparison = ""
        if explicit_label and candidate_district:
            district_label_comparison = (
                "MATCH"
                if norm(explicit_label) == norm(candidate_district)
                else "REVIEW_MISMATCH_OR_CELL_ALIGNMENT"
            )

        output.append(
            {
                "schedule_id": row.get("schedule_id", ""),
                "schedule_row": row.get("schedule_row", ""),
                "printed_serial": row.get("printed_serial", ""),
                "printed_serial_text": row.get("printed_serial_text", ""),
                "source_pdf": row.get("source_pdf", ""),
                "source_page": row.get("source_page", ""),
                "schedule_district_text": schedule_district,
                "explicit_district_cell_label": explicit_label,
                "schedule_mandal_text": mandal,
                "schedule_village_text": village,
                "candidate_match_status": status,
                "exact_candidate_count": len(matches),
                "candidate_ids": "|".join(str(item.get(candidate_id_field, "")) for item in matches),
                "candidate_code": unique.get("DMV_Code", unique.get("vlgcd11", unique.get("DMV", ""))),
                "candidate_2011_village_code": unique.get("vlgcd11", ""),
                "candidate_1991_dmv_code": unique.get("DMVcode91", unique.get("DMV", "")),
                "candidate_district": candidate_district,
                "candidate_mandal": unique.get(candidate_mandal_field, ""),
                "candidate_village": unique.get(candidate_village_field, ""),
                "candidate_admin_or_tru": unique.get("Admin", unique.get("TRU", "")),
                "explicit_district_label_comparison": district_label_comparison,
                "review_status": "UNREVIEWED_CANDIDATE_ONLY",
                "fuzzy_matching_used": False,
                "boundary_certified": False,
            }
        )
    write_csv(output_path, output)
    return {
        "output": output_path.relative_to(ROOT).as_posix(),
        "schedule_row_count": len(schedule_rows),
        "match_status_counts": dict(Counter(row["candidate_match_status"] for row in output)),
        "rows_with_explicit_district_comparison": sum(bool(row["explicit_district_cell_label"]) for row in output),
        "rows_with_candidate_district_mismatch_review": sum(
            row["explicit_district_label_comparison"] == "REVIEW_MISMATCH_OR_CELL_ALIGNMENT"
            for row in output
        ),
        "candidate_match_is_not_certification": True,
    }


def attribute_comparison() -> dict:
    tis_rows = read_csv(ATTRIBUTE_DIR / "tis_village_2011.csv")
    query_rows = read_csv(ATTRIBUTE_DIR / "tis_query_village.csv")
    lis_rows = read_csv(ATTRIBUTE_DIR / "lis_admin_village.csv")

    def keyed(rows, field):
        grouped = defaultdict(list)
        for row in rows:
            value = norm(row.get(field))
            if value:
                grouped[value].append(row)
        return grouped

    tis_codes = keyed(tis_rows, "vlgcd11")
    query_codes = keyed(query_rows, "vlgcd11")
    shared_codes = set(tis_codes) & set(query_codes)
    unique_shared = [code for code in shared_codes if len(tis_codes[code]) == 1 and len(query_codes[code]) == 1]
    field_mismatches = Counter()
    for code in unique_shared:
        left, right = tis_codes[code][0], query_codes[code][0]
        for field in ("VILLAGE_NAME", "MANDAL_NAME", "DISTRICT_NAME", "DMV"):
            if norm(left.get(field)) != norm(right.get(field)):
                field_mismatches[field] += 1

    def name_keys(rows, district, mandal, village):
        return {
            (norm(row.get(district)), norm(row.get(mandal)), norm(row.get(village)))
            for row in rows
            if all((norm(row.get(district)), norm(row.get(mandal)), norm(row.get(village))))
        }

    tis_name_keys = name_keys(tis_rows, "DISTRICT_NAME", "MANDAL_NAME", "VILLAGE_NAME")
    query_name_keys = name_keys(query_rows, "DISTRICT_NAME", "MANDAL_NAME", "VILLAGE_NAME")
    lis_name_keys = name_keys(lis_rows, "District", "Mandal", "Village")
    tis_dmv = keyed(tis_rows, "DMV")
    lis_dmv = keyed(lis_rows, "DMV_1991")
    shared_dmv = set(tis_dmv) & set(lis_dmv)

    return {
        "run_utc": datetime.now(timezone.utc).isoformat(),
        "status": "ATTRIBUTE_COMPARISON_COMPLETE_VINTAGE_RECONCILIATION_REQUIRED",
        "candidate_only": True,
        "TIS_vs_TIS_Query": {
            "TIS_records": len(tis_rows),
            "TIS_Query_records": len(query_rows),
            "TIS_unique_nonblank_vlgcd11": sum(len(items) == 1 for items in tis_codes.values()),
            "TIS_Query_unique_nonblank_vlgcd11": sum(len(items) == 1 for items in query_codes.values()),
            "shared_vlgcd11_values": len(shared_codes),
            "shared_values_unique_in_both": len(unique_shared),
            "mismatched_fields_among_unique_shared_codes": dict(field_mismatches),
            "unique_normalized_district_mandal_village_keys_TIS": len(tis_name_keys),
            "unique_normalized_district_mandal_village_keys_TIS_Query": len(query_name_keys),
            "shared_normalized_district_mandal_village_keys": len(tis_name_keys & query_name_keys),
        },
        "TIS_vs_LIS_Admin": {
            "TIS_records": len(tis_rows),
            "LIS_records": len(lis_rows),
            "shared_normalized_district_mandal_village_keys": len(tis_name_keys & lis_name_keys),
            "shared_DMV_1991_to_TIS_DMV_values": len(shared_dmv),
            "note": "Attribute-level overlap only; does not compare geometry or establish a shared vintage.",
        },
    }


def main() -> None:
    schedule_2008 = read_csv(SCHEDULE_DIR / "go_570_2008_schedule_extracted.csv")
    included_2025 = read_csv(SCHEDULE_DIR / "go_68_2025_included_schedule_extracted.csv")
    excluded_2025 = read_csv(SCHEDULE_DIR / "go_68_2025_excluded_schedule_extracted.csv")
    tis_rows = read_csv(ATTRIBUTE_DIR / "tis_village_2011.csv")
    hmda_frames = [
        gpd.read_file(path)
        for path in sorted(TIS_HMDA_DIR.glob("*.json"))
    ]
    if not hmda_frames:
        raise FileNotFoundError(f"candidate TIS HMDA geometry is missing: {TIS_HMDA_DIR}")
    hmda_candidates = pd.concat(hmda_frames, ignore_index=True).to_dict("records")

    summary = {
        "run_utc": datetime.now(timezone.utc).isoformat(),
        "status": "EXACT_CANDIDATE_MATCHES_ONLY_NO_BOUNDARY_CERTIFIED",
        "matching_rule": "Unicode normalization, casefolding, and punctuation/whitespace removal; exact mandal+village key only",
        "fuzzy_matching_used": False,
        "matches": {
            "HMDA_2008_to_TIS_HMDA_ORR_GHMC_candidate": match_schedule(
                schedule_2008,
                hmda_candidates,
                "DMV_Code",
                "Mandal_Nam",
                "V_Name",
                OUTPUT_DIR / "go_570_to_tis_hmda_candidate_matches.csv",
                schedule_district_field="district",
            ),
            "HMR_2025_included_to_TIS_2011_candidate": match_schedule(
                included_2025,
                tis_rows,
                "OBJECTID",
                "MANDAL_NAME",
                "VILLAGE_NAME",
                OUTPUT_DIR / "go_68_included_to_tis_candidate_matches.csv",
                schedule_district_field="district",
            ),
            "HMR_2025_excluded_to_TIS_2011_candidate": match_schedule(
                excluded_2025,
                tis_rows,
                "OBJECTID",
                "MANDAL_NAME",
                "VILLAGE_NAME",
                OUTPUT_DIR / "go_68_excluded_to_tis_candidate_matches.csv",
                schedule_district_field="district",
            ),
        },
        "review_notes": [
            "Exact name/mandal agreement identifies candidates only; source geometry and administrative vintages remain unverified.",
            "The 2025 schedule's vertically merged district cells are not assigned to every row by this script.",
            "2008 legacy district names are not equated to later districts without a reviewed crosswalk.",
        ],
    }
    ATTRIBUTE_COMPARISON_PATH.write_text(
        json.dumps(attribute_comparison(), indent=2), encoding="utf-8"
    )
    SUMMARY_PATH.write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(json.dumps(summary, indent=2))
    print(f"TGRAC attribute comparison: {ATTRIBUTE_COMPARISON_PATH}")


if __name__ == "__main__":
    main()

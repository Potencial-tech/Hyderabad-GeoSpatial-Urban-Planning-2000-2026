#!/usr/bin/env python3
"""Inspect local Census source files and emit content/provenance inventories."""
from __future__ import annotations

import csv
import hashlib
import json
import re
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

from openpyxl import load_workbook
from pypdf import PdfReader

ROOT = Path(__file__).resolve().parents[1]
LOG_PATH = ROOT / "metadata" / "census_acquisition_log.csv"
INVENTORY_PATH = ROOT / "metadata" / "census_content_inventory.csv"
UNIT_PATH = ROOT / "metadata" / "census_admin_unit_coverage.csv"
VARIABLE_PATH = ROOT / "metadata" / "census_variable_inventory.csv"
RUN_PATH = ROOT / "metadata" / "census_inspection_run.json"
SOURCE_DIRS = (ROOT / "raw" / "census2001", ROOT / "raw" / "census2011")

PCA_FAMILIES = {
    "No_HH": "households",
    "TOT_P": "total_population",
    "TOT_M": "total_population_by_sex",
    "TOT_F": "total_population_by_sex",
    "P_06": "population_age_0_6",
    "M_06": "population_age_0_6_by_sex",
    "F_06": "population_age_0_6_by_sex",
    "P_SC": "scheduled_caste_population",
    "M_SC": "scheduled_caste_population_by_sex",
    "F_SC": "scheduled_caste_population_by_sex",
    "P_ST": "scheduled_tribe_population",
    "M_ST": "scheduled_tribe_population_by_sex",
    "F_ST": "scheduled_tribe_population_by_sex",
    "P_LIT": "literate_population",
    "M_LIT": "literate_population_by_sex",
    "F_LIT": "literate_population_by_sex",
    "P_ILL": "illiterate_population",
    "M_ILL": "illiterate_population_by_sex",
    "F_ILL": "illiterate_population_by_sex",
    "M_ILL": "illiterate_population_by_sex",
    "F_ILL": "illiterate_population_by_sex",
    "TOT_WORK_P": "total_workers",
    "MAINWORK_P": "main_workers",
    "MARGWORK_P": "marginal_workers",
    "NON_WORK_P": "non_workers",
    "NON_WORK_M": "non_workers_by_sex",
    "NON_WORK_F": "non_workers_by_sex",
}
IDENTIFIER_FIELDS = (
    "State",
    "District",
    "Subdistt",
    "Town/Village",
    "Ward",
    "EB",
    "Level",
    "Name",
)
KEY_FIELDS = (*IDENTIFIER_FIELDS, "TRU")
PDF_TERMS = (
    "district census handbook",
    "primary census abstract",
    "village directory",
    "town directory",
    "main workers",
    "marginal workers",
    "literacy",
    "amenities",
)


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def read_source_log() -> dict[str, dict]:
    if not LOG_PATH.is_file():
        return {}
    with LOG_PATH.open("r", newline="", encoding="utf-8-sig") as stream:
        return {row["original_filename"]: row for row in csv.DictReader(stream)}


def as_text(value) -> str:
    return "" if value is None else str(value).strip()


def field_family(name: str) -> str:
    if name in PCA_FAMILIES:
        return PCA_FAMILIES[name]
    if name.startswith("MAIN_CL_"):
        return "main_cultivators_by_sex"
    if name.startswith("MAIN_AL_"):
        return "main_agricultural_labourers_by_sex"
    if name.startswith("MAIN_HH_"):
        return "main_household_industry_workers_by_sex"
    if name.startswith("MAIN_OT_"):
        return "main_other_workers_by_sex"
    if name.startswith("MARG_CL_"):
        return "marginal_cultivators_by_sex_and_duration"
    if name.startswith("MARG_AL_"):
        return "marginal_agricultural_labourers_by_sex_and_duration"
    if name.startswith("MARG_HH_"):
        return "marginal_household_industry_workers_by_sex_and_duration"
    if name.startswith("MARG_OT_"):
        return "marginal_other_workers_by_sex_and_duration"
    if name.startswith("MARGWORK_3_6_"):
        return "marginal_workers_3_to_6_months_by_sex"
    if name.startswith("MARGWORK_0_3_"):
        return "marginal_workers_0_to_3_months_by_sex"
    if name.startswith("MARGWORK_"):
        return "marginal_workers_by_sex"
    if name.startswith("MAINWORK_"):
        return "main_workers_by_sex"
    if name.startswith("TOT_WORK_"):
        return "total_workers_by_sex"
    if name in IDENTIFIER_FIELDS:
        return "administrative_identifiers"
    return "other_pca_field"


def inspect_pdf(path: Path) -> dict:
    reader = PdfReader(str(path), strict=False)
    texts = []
    extraction_errors = 0
    for page in reader.pages:
        try:
            texts.append(page.extract_text() or "")
        except Exception:
            texts.append("")
            extraction_errors += 1
    full_text = "\n".join(texts).lower()
    return {
        "inspection_status": "CONTENT_TEXT_EXTRACTED" if any(texts) else "BLOCKED_OCR_REQUIRED",
        "page_count": len(reader.pages),
        "text_page_count": sum(bool(text.strip()) for text in texts),
        "extractable_characters": sum(len(text) for text in texts),
        "text_extraction_errors": extraction_errors,
        "pca_terms_found": "|".join(term for term in PDF_TERMS if term in full_text),
        "administrative_coverage_verified_from_title": "",
        "notes": "Text extraction is not a substitute for page-by-page review of tabular values.",
    }


def inspect_workbook(path: Path, inventory_row: dict, units: list[dict], variables: list[dict]) -> dict:
    workbook = load_workbook(path, read_only=True, data_only=True)
    sheet_summaries = []
    all_rows = 0
    level_counts: Counter = Counter()
    tru_counts: Counter = Counter()
    subdistricts: set[tuple[str, str]] = set()
    local_units: dict[tuple, set[str]] = {}
    all_headers: list[str] = []
    duplicate_keys = 0
    required_key_missing = 0
    district_names: set[str] = set()
    district_codes: set[str] = set()
    total_rows = []

    for sheet in workbook.worksheets:
        rows = sheet.iter_rows(values_only=True)
        header_values = next(rows, None)
        if not header_values:
            continue
        headers = [as_text(value) for value in header_values]
        all_headers = headers
        indexes = {name: index for index, name in enumerate(headers) if name}
        data_rows = [tuple(row) for row in rows]
        all_rows += len(data_rows)
        key_indexes = [indexes[name] for name in KEY_FIELDS if name in indexes]
        seen_keys = set()
        for row in data_rows:
            row_values = [row[index] if index < len(row) else None for index in range(len(headers))]
            record = {name: as_text(row_values[index]) for name, index in indexes.items()}
            level = record.get("Level", "")
            tru = record.get("TRU", "")
            level_counts[level] += 1
            tru_counts[tru] += 1
            if any(not record.get(name) for name in ("State", "District", "Level", "Name")):
                required_key_missing += 1
            key = tuple(as_text(row[index]) for index in key_indexes)
            if key in seen_keys:
                duplicate_keys += 1
            seen_keys.add(key)
            if level == "DISTRICT":
                district_names.add(record.get("Name", ""))
                district_codes.add(record.get("District", ""))
                if tru == "Total":
                    total_rows.append(record)
            if level == "SUB-DISTRICT" and tru == "Total":
                subdistricts.add((record.get("Subdistt", ""), record.get("Name", "")))

            if level in {"DISTRICT", "SUB-DISTRICT", "VILLAGE", "TOWN", "WARD"}:
                unit_key = tuple(record.get(name, "") for name in IDENTIFIER_FIELDS)
                if unit_key not in local_units:
                    local_units[unit_key] = set()
                if tru:
                    local_units[unit_key].add(tru)

        sheet_summaries.append(
            {
                "sheet": sheet.title,
                "data_rows": len(data_rows),
                "columns": len(headers),
                "level_counts": dict(level_counts),
                "tru_counts": dict(tru_counts),
            }
        )

    for key, tru_values in local_units.items():
        record = dict(zip(IDENTIFIER_FIELDS, key))
        level = record.get("Level", "")
        code_fields = {
            "State": record.get("State", ""),
            "District": record.get("District", ""),
            "Subdistt": record.get("Subdistt", "") if level in {"SUB-DISTRICT", "VILLAGE", "TOWN", "WARD"} else "",
            "Town/Village": record.get("Town/Village", "") if level in {"VILLAGE", "TOWN", "WARD"} else "",
            "Ward": record.get("Ward", "") if level == "WARD" else "",
            "EB": record.get("EB", "") if level == "EB" else "",
        }
        units.append(
            {
                "census_year": inventory_row["census_year"],
                "source_file": path.name,
                "source_url": inventory_row["source_url"],
                "state_code": code_fields["State"],
                "district_code": code_fields["District"],
                "subdistrict_code": code_fields["Subdistt"],
                "local_unit_code": code_fields["Town/Village"] or code_fields["Ward"],
                "enumeration_block_code": code_fields["EB"],
                "unit_type": level,
                "unit_name": re.sub(r"\s+", " ", str(record.get("Name", "")).strip()),
                "rural_urban_profiles": "|".join(sorted(tru_values)),
            }
        )

    for header in all_headers:
        variables.append(
            {
                "census_year": inventory_row["census_year"],
                "source_file": path.name,
                "worksheet": "|".join(sheet.title for sheet in workbook.worksheets),
                "field_name": header,
                "field_family": field_family(header),
                "field_scope": "PCA field label recorded exactly as published; expand via Census metadata before analytical recoding.",
            }
        )

    inventory_row.update(
        {
            "inspection_status": "CONTENT_INSPECTED" if sheet_summaries else "BLOCKED_NO_WORKSHEETS",
            "worksheets": "|".join(sheet.title for sheet in workbook.worksheets),
            "data_rows": all_rows,
            "column_count": len(all_headers),
            "district_codes": "|".join(sorted(code for code in district_codes if code)),
            "district_names": "|".join(sorted(name for name in district_names if name)),
            "subdistrict_count": len(subdistricts),
            "subdistrict_code_name_pairs": "|".join(
                f"{code}:{name}" for code, name in sorted(subdistricts)
            ),
            "level_counts_json": json.dumps(dict(level_counts), sort_keys=True),
            "rural_urban_row_counts_json": json.dumps(dict(tru_counts), sort_keys=True),
            "duplicate_source_keys": duplicate_keys,
            "rows_missing_core_identifiers": required_key_missing,
            "indicator_field_count": sum(header not in IDENTIFIER_FIELDS for header in all_headers),
            "indicator_fields": "|".join(header for header in all_headers if header not in IDENTIFIER_FIELDS),
            "district_total_rows_json": json.dumps(total_rows, ensure_ascii=False),
            "notes": "|".join(
                f"{item['sheet']}:{item['data_rows']} rows/{item['columns']} columns"
                for item in sheet_summaries
            ),
        }
    )
    return inventory_row


def main() -> None:
    source_log = read_source_log()
    paths = sorted(
        path
        for folder in SOURCE_DIRS
        if folder.exists()
        for path in folder.rglob("*")
        if path.is_file() and path.name != ".gitkeep"
    )
    inventory_rows = []
    unit_rows: list[dict] = []
    variable_rows: list[dict] = []
    for path in paths:
        source = source_log.get(path.name, {})
        recorded_hash = source.get("sha256", "")
        actual_hash = sha256(path)
        row = {
            "census_year": source.get("census_year", ""),
            "source_file": path.name,
            "source_url": source.get("download_url", ""),
            "provider": source.get("provider", ""),
            "retrieved_date": source.get("download_date", ""),
            "rights_note": source.get("rights_note", ""),
            "relative_path": path.relative_to(ROOT).as_posix(),
            "size_bytes": path.stat().st_size,
            "recorded_sha256": recorded_hash,
            "actual_sha256": actual_hash,
            "checksum_matches_register": actual_hash == recorded_hash if recorded_hash else False,
            "file_type": path.suffix.lower(),
            "inspection_status": "PENDING",
            "worksheets": "",
            "page_count": "",
            "text_page_count": "",
            "extractable_characters": "",
            "text_extraction_errors": "",
            "data_rows": "",
            "column_count": "",
            "district_codes": "",
            "district_names": "",
            "subdistrict_count": "",
            "subdistrict_code_name_pairs": "",
            "level_counts_json": "",
            "rural_urban_row_counts_json": "",
            "duplicate_source_keys": "",
            "rows_missing_core_identifiers": "",
            "indicator_field_count": "",
            "indicator_fields": "",
            "district_total_rows_json": "",
            "pca_terms_found": "",
            "notes": "",
        }
        if path.suffix.lower() == ".pdf":
            row.update(inspect_pdf(path))
        elif path.suffix.lower() in {".xlsx", ".xlsm"}:
            row = inspect_workbook(path, row, unit_rows, variable_rows)
        else:
            row["inspection_status"] = "BLOCKED_UNSUPPORTED_FORMAT"
        if not row["checksum_matches_register"]:
            row["inspection_status"] = "FAIL_CHECKSUM_MISMATCH_OR_UNREGISTERED"
            row["notes"] = f"{row['notes']}|register checksum missing or does not match".strip("|")
        inventory_rows.append(row)

    INVENTORY_PATH.parent.mkdir(parents=True, exist_ok=True)
    inventory_fields = list(inventory_rows[0]) if inventory_rows else [
        "census_year", "source_file", "source_url", "provider", "retrieved_date", "rights_note",
        "relative_path", "size_bytes", "recorded_sha256", "actual_sha256", "checksum_matches_register",
        "file_type", "inspection_status", "worksheets", "page_count", "text_page_count",
        "extractable_characters", "text_extraction_errors", "data_rows", "column_count", "district_codes",
        "district_names", "subdistrict_count", "subdistrict_code_name_pairs", "level_counts_json",
        "rural_urban_row_counts_json", "duplicate_source_keys", "rows_missing_core_identifiers",
        "indicator_field_count", "indicator_fields", "pca_terms_found", "notes",
        "district_total_rows_json",
    ]
    for path, rows, fields in (
        (INVENTORY_PATH, inventory_rows, inventory_fields),
        (UNIT_PATH, unit_rows, list(unit_rows[0]) if unit_rows else [
            "census_year", "source_file", "source_url", "state_code", "district_code", "subdistrict_code",
            "local_unit_code", "enumeration_block_code", "unit_type", "unit_name", "rural_urban_profiles",
        ]),
        (VARIABLE_PATH, variable_rows, ["census_year", "source_file", "worksheet", "field_name", "field_family", "field_scope"]),
    ):
        with path.open("w", newline="", encoding="utf-8-sig") as stream:
            writer = csv.DictWriter(stream, fieldnames=fields, extrasaction="ignore")
            writer.writeheader()
            writer.writerows(rows)

    summary = {
        "run_utc": datetime.now(timezone.utc).isoformat(),
        "source_file_count": len(paths),
        "inspected_file_count": sum(row["inspection_status"] in {"CONTENT_TEXT_EXTRACTED", "CONTENT_INSPECTED"} for row in inventory_rows),
        "checksum_match_count": sum(row["checksum_matches_register"] for row in inventory_rows),
        "workbook_unit_record_count": len(unit_rows),
        "workbook_variable_record_count": len(variable_rows),
        "census_geographic_scope": "Only sources presently in raw/census2001 and raw/census2011; no study-area-complete crosswalk is asserted.",
        "status": "BLOCKED_NO_CENSUS_FILES" if not paths else "INSPECTED_WITH_COVERAGE_LIMITATIONS",
        "outputs": [path.relative_to(ROOT).as_posix() for path in (INVENTORY_PATH, UNIT_PATH, VARIABLE_PATH)],
    }
    RUN_PATH.write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()

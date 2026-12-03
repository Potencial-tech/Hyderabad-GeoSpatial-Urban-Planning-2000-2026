#!/usr/bin/env python3
"""Extract candidate schedule rows from acquired government orders.

The output is deliberately stored under the Git-ignored interim directory.
PDF text extraction is a transcription aid only and is never boundary
certification or an accepted fuzzy match.
"""
from __future__ import annotations

import csv
import hashlib
import json
import re
import unicodedata
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

import pdfplumber

ROOT = Path(__file__).resolve().parents[1]
GO_570 = ROOT / "raw" / "boundaries" / "source_documents" / "OT8.pdf"
GO_68 = ROOT / "raw" / "boundaries" / "source_documents" / "G.O.Ms.No.68_HMDA_EXPANSION_GO_12-03-2025.pdf"
OUTPUT_DIR = ROOT / "interim" / "boundaries"
SUMMARY_PATH = ROOT / "metadata" / "boundary_schedule_extraction_summary.json"
GO_570_URL = "https://www.hmda.gov.in/wp-content/uploads/2020/07/OT8.pdf"
GO_68_URL = "https://tg-bn-website-assets.flowwlabs.tech/GOs-and-ACTs/G.O.Ms.No.68_HMDA_EXPANSION_GO_12-03-2025.pdf"
DISTRICT_NAMES = (
    "Hyderabad",
    "Mahabubnagar",
    "Medak",
    "Medchal-Malkajgiri",
    "Nalgonda",
    "Nagarkurnool",
    "Rangareddy",
    "Sangareddy",
    "Siddipet",
    "Vikarabad",
    "Yadadri Bhuvanagiri",
)


def file_sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def clean_text(words) -> str:
    return " ".join(
        word["text"].strip()
        for word in words
        if word["text"].strip() and word["text"].strip() not in {"-", "–", "—"}
    )


def serial_number(value: str) -> int | None:
    value = value.strip()
    if not re.fullmatch(r"[\d,.\-–—]+", value):
        return None
    digits = re.sub(r"\D", "", value)
    return int(digits) if 1 <= len(digits) <= 4 else None


def extract_2008_rows() -> list[dict]:
    records = []
    with pdfplumber.open(GO_570) as pdf:
        for page_index in range(1, len(pdf.pages)):
            page = pdf.pages[page_index]
            words = sorted(page.extract_words(), key=lambda word: (word["top"], word["x0"]))
            min_top = 440 if page_index == 1 else 0
            anchors = [
                word
                for word in words
                if 100 <= word["x0"] < 148
                and word["top"] >= min_top
                and serial_number(word["text"]) is not None
            ]
            for anchor_index, anchor in enumerate(anchors):
                page_end = (
                    anchors[anchor_index + 1]["top"] - 2
                    if anchor_index + 1 < len(anchors)
                    else min(page.height, anchor["top"] + 20)
                )
                row_words = [
                    word
                    for word in words
                    if anchor["top"] - 5 <= word["top"] < page_end
                ]
                village_words = [word for word in row_words if 155 <= word["x0"] < 297]
                mandal_words = [word for word in row_words if 297 <= word["x0"] < 424]
                district_words = [word for word in row_words if word["x0"] >= 424]
                records.append(
                    {
                        "schedule_id": "HMDA_2008_GO_570",
                        "schedule_row": len(records) + 1,
                        "printed_serial": serial_number(anchor["text"]),
                        "printed_serial_text": anchor["text"],
                        "district": clean_text(district_words),
                        "mandal": clean_text(mandal_words),
                        "village": clean_text(village_words),
                        "source_pdf": GO_570.name,
                        "source_page": page_index + 1,
                        "extraction_status": "PDF_TEXT_UNREVIEWED",
                    }
                )
    return records


def normalized_key(value: str) -> str:
    value = unicodedata.normalize("NFKD", value).casefold()
    value = "".join(char for char in value if not unicodedata.combining(char))
    return re.sub(r"[^a-z0-9]", "", value)


DISTRICT_KEYS = {normalized_key(name): name for name in DISTRICT_NAMES}


def district_label(row_words: list[dict]) -> tuple[str, list[dict]]:
    left_words = [word for word in row_words if 95 <= word["x0"] < 180]
    text = clean_text(left_words)
    key = normalized_key(text)
    match = DISTRICT_KEYS.get(key)
    if match:
        return match, left_words
    for district_key, district_name in DISTRICT_KEYS.items():
        if district_key and district_key in key:
            return district_name, left_words
    return "", []


def extract_go_68_pages(
    page_indices: list[int], schedule_id: str, excluded_schedule: bool = False
) -> list[dict]:
    records = []
    with pdfplumber.open(GO_68) as pdf:
        for page_index in page_indices:
            page = pdf.pages[page_index]
            words = sorted(page.extract_words(), key=lambda word: (word["top"], word["x0"]))
            if excluded_schedule:
                min_top = 270 if page_index == 2 else 80
                anchors = [
                    word
                    for word in words
                    if 115 <= word["x0"] < 145
                    and word["top"] >= min_top
                    and serial_number(word["text"]) is not None
                ]
            else:
                anchors = [
                    word
                    for word in words
                    if 55 <= word["x0"] < 96
                    and word["top"] >= 80
                    and serial_number(word["text"]) is not None
                ]
            for anchor_index, anchor in enumerate(anchors):
                page_end = (
                    anchors[anchor_index + 1]["top"] - 2
                    if anchor_index + 1 < len(anchors)
                    else min(page.height, anchor["top"] + 20)
                )
                row_words = [
                    word
                    for word in words
                    if anchor["top"] - 5 <= word["top"] < page_end
                ]
                explicit_district, district_words = district_label(row_words)
                district_word_ids = {id(word) for word in district_words}
                if excluded_schedule:
                    mandal_words = [
                        word
                        for word in row_words
                        if 200 <= word["x0"] < 265 and id(word) not in district_word_ids
                    ]
                    village_words = [word for word in row_words if word["x0"] >= 265]
                else:
                    mandal_words = [
                        word
                        for word in row_words
                        if 160 <= word["x0"] < 285 and id(word) not in district_word_ids
                    ]
                    village_words = [word for word in row_words if word["x0"] >= 285]
                records.append(
                    {
                        "schedule_id": schedule_id,
                        "schedule_row": len(records) + 1,
                        "printed_serial": serial_number(anchor["text"]),
                        "printed_serial_text": anchor["text"],
                        "explicit_district_label": explicit_district,
                        "mandal": clean_text(mandal_words),
                        "village": clean_text(village_words),
                        "source_pdf": GO_68.name,
                        "source_page": page_index + 1,
                        "extraction_status": "PDF_TEXT_UNREVIEWED",
                    }
                )
    return records


def write_rows(path: Path, rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    if not rows:
        raise ValueError(f"no schedule rows extracted for {path.name}")
    with path.open("w", newline="", encoding="utf-8-sig") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def sequence_summary(rows: list[dict], expected: int) -> dict:
    printed = [row["printed_serial"] for row in rows]
    missing_fields = sum(not row.get("mandal") or not row.get("village") for row in rows)
    duplicates = Counter(
        (normalized_key(row.get("district", "")), normalized_key(row["mandal"]), normalized_key(row["village"]))
        for row in rows
    )
    return {
        "extracted_row_count": len(rows),
        "expected_row_count": expected,
        "printed_serials_unique_and_sequential": printed == list(range(1, expected + 1)),
        "rows_missing_mandal_or_village_text": missing_fields,
        "duplicate_normalized_schedule_triples": sum(value > 1 for value in duplicates.values()),
        "schedule_row_status": "UNREVIEWED_TEXT_EXTRACTION",
    }


def main() -> None:
    if not GO_570.is_file() or not GO_68.is_file():
        raise FileNotFoundError("acquire official G.O. 570 and G.O. 68 PDFs before extracting schedules")

    schedule_2008 = extract_2008_rows()
    included_2025 = extract_go_68_pages(list(range(4, 30)), "HMR_2025_GO_68_INCLUDED")
    excluded_2025 = extract_go_68_pages(
        [2, 3], "HMR_2025_GO_68_EXCLUDED", excluded_schedule=True
    )

    paths = {
        "HMDA_2008_schedule_candidate": OUTPUT_DIR / "go_570_2008_schedule_extracted.csv",
        "HMR_2025_included_schedule_candidate": OUTPUT_DIR / "go_68_2025_included_schedule_extracted.csv",
        "HMR_2025_excluded_schedule_candidate": OUTPUT_DIR / "go_68_2025_excluded_schedule_extracted.csv",
    }
    for key, rows in (
        ("HMDA_2008_schedule_candidate", schedule_2008),
        ("HMR_2025_included_schedule_candidate", included_2025),
        ("HMR_2025_excluded_schedule_candidate", excluded_2025),
    ):
        write_rows(paths[key], rows)

    summary = {
        "run_utc": datetime.now(timezone.utc).isoformat(),
        "status": "UNREVIEWED_CANDIDATE_EXTRACTION",
        "sources": [
            {"path": GO_570.relative_to(ROOT).as_posix(), "url": GO_570_URL, "sha256": file_sha256(GO_570)},
            {"path": GO_68.relative_to(ROOT).as_posix(), "url": GO_68_URL, "sha256": file_sha256(GO_68)},
        ],
        "schedules": {
            "HMDA_2008_GO_570": {
                **sequence_summary(schedule_2008, 849),
                "municipal_entities_outside_the_village_table": [
                    "Greater Hyderabad Municipal Corporation",
                    "Sangareddy Municipality",
                    "Bhuvanagiri Municipality",
                ],
                "candidate_output": paths["HMDA_2008_schedule_candidate"].relative_to(ROOT).as_posix(),
            },
            "HMR_2025_GO_68_included": {
                **sequence_summary(included_2025, 1355),
                "unique_explicit_district_cell_labels": sorted(
                    {row["explicit_district_label"] for row in included_2025 if row["explicit_district_label"]}
                ),
                "candidate_output": paths["HMR_2025_included_schedule_candidate"].relative_to(ROOT).as_posix(),
            },
            "HMR_2025_GO_68_excluded": {
                **sequence_summary(excluded_2025, 36),
                "unique_explicit_district_cell_labels": sorted(
                    {row["explicit_district_label"] for row in excluded_2025 if row["explicit_district_label"]}
                ),
                "candidate_output": paths["HMR_2025_excluded_schedule_candidate"].relative_to(ROOT).as_posix(),
            },
        },
        "review_notes": [
            "PDF text extraction can contain OCR/transcription errors; every row still requires comparison with the source page.",
            "No fuzzy name match is accepted automatically.",
            "The included 2025 district column is vertically merged; labels are recorded only where text appears on a row.",
            "No geometry membership, topology, legal area, or boundary certification is asserted by this extraction.",
            "Extracted schedule CSV files are in the Git-ignored interim directory pending rights and row review.",
        ],
    }
    SUMMARY_PATH.parent.mkdir(parents=True, exist_ok=True)
    SUMMARY_PATH.write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()

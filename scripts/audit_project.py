#!/usr/bin/env python3
"""Inventory project data and classify source files by lightweight QA status."""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
import posixpath
import xml.etree.ElementTree as ET
import zipfile
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA_DIRS = ("raw", "interim", "processed", "outputs")
EXPECTED_RAW_DATASETS = (
    "boundaries",
    "landsat",
    "sentinel2",
    "census2001",
    "census2011",
    "tgrac_lulc",
    "ghsl",
    "climate",
    "osm",
    "agency",
)
STATUSES = ("PASSED", "WARNING", "FAILED", "NOT_ACQUIRED")
STATUS_RANK = {"PASSED": 0, "WARNING": 1, "FAILED": 2, "NOT_ACQUIRED": -1}
RASTER_EXTENSIONS = {".tif", ".tiff"}
VECTOR_EXTENSIONS = {".gpkg", ".shp", ".geojson"}
TABULAR_EXTENSIONS = {".csv", ".xlsx", ".xlsm"}
SHAPEFILE_PART_EXTENSIONS = {".shx", ".dbf", ".prj", ".cpg", ".qix"}


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def audit_csv(path: Path) -> dict:
    with path.open("r", newline="", encoding="utf-8-sig") as stream:
        reader = csv.reader(stream)
        header = next(reader, None)
        if not header or not any(cell.strip() for cell in header):
            raise ValueError("CSV has no header row")
        blank_headers = [index for index, cell in enumerate(header) if not cell.strip()]
        duplicate_headers = len(set(header)) != len(header)
        row_count = sum(1 for _ in reader)
    notes = []
    if blank_headers:
        notes.append("blank column name(s)")
    if duplicate_headers:
        notes.append("duplicate column name(s)")
    if not row_count:
        notes.append("header only; no data rows")
    return {
        "audit_status": "WARNING" if notes else "PASSED",
        "audit_notes": "; ".join(notes),
        "row_count": row_count,
        "column_count": len(header),
        "columns": "|".join(header),
    }


def audit_raster(path: Path) -> dict:
    import numpy as np
    import rasterio

    valid_counts = []
    pixel_counts = []
    with rasterio.open(path) as dataset:
        pixel_resolution = dataset.res
        for band in range(1, dataset.count + 1):
            valid = pixels = 0
            for _, window in dataset.block_windows(band):
                mask = dataset.read_masks(band, window=window)
                valid += int(np.count_nonzero(mask))
                pixels += int(mask.size)
            valid_counts.append(valid)
            pixel_counts.append(pixels)
        fractions = [
            (valid / pixels if pixels else None)
            for valid, pixels in zip(valid_counts, pixel_counts)
        ]
        details = {
            "crs": str(dataset.crs) if dataset.crs else "",
            "width": dataset.width,
            "height": dataset.height,
            "band_count": dataset.count,
            "dtype": "|".join(dataset.dtypes),
            "nodata": dataset.nodata,
            "bounds": "|".join(str(value) for value in dataset.bounds),
            "resolution": "|".join(str(value) for value in dataset.res),
            "valid_data_fraction_by_band": "|".join(
                "" if value is None else f"{value:.8f}" for value in fractions
            ),
        }
    warnings = []
    if not details["crs"]:
        warnings.append("missing CRS")
    if details["width"] <= 0 or details["height"] <= 0 or details["band_count"] <= 0:
        warnings.append("invalid raster dimensions or band count")
    if any(
        value is None or not math.isfinite(value) or value == 0
        for value in pixel_resolution
    ):
        warnings.append("invalid pixel resolution")
    details.update(
        audit_status="WARNING" if warnings else "PASSED",
        audit_notes="; ".join(warnings),
    )
    return details


def audit_vector(path: Path) -> dict:
    import geopandas as gpd

    frame = gpd.read_file(path)
    if frame.geometry is None:
        raise ValueError("vector has no geometry column")
    geometry = frame.geometry
    null_count = int(geometry.isna().sum())
    empty_count = int(geometry.is_empty.sum())
    invalid_count = int((~geometry.is_valid).sum())
    warnings = []
    if not frame.crs:
        warnings.append("missing CRS")
    if len(frame) == 0:
        warnings.append("no features")
    if null_count or empty_count or invalid_count:
        warnings.append(
            f"geometry issues: null={null_count}, empty={empty_count}, invalid={invalid_count}"
        )
    if int(frame.duplicated().sum()):
        warnings.append("duplicate full rows")
    details = {
        "audit_status": "WARNING" if warnings else "PASSED",
        "audit_notes": "; ".join(warnings),
        "crs": str(frame.crs) if frame.crs else "",
        "feature_count": len(frame),
        "geometry_types": "|".join(
            f"{kind}:{count}" for kind, count in geometry.geom_type.value_counts().items()
        ),
        "null_geometry_count": null_count,
        "empty_geometry_count": empty_count,
        "invalid_geometry_count": invalid_count,
        "duplicate_full_rows": int(frame.duplicated().sum()),
        "bounds": "|".join(str(value) for value in frame.total_bounds)
        if len(frame)
        else "",
        "columns": "|".join(str(column) for column in frame.columns),
    }
    return details


def audit_excel(path: Path) -> dict:
    with zipfile.ZipFile(path) as archive:
        damaged_member = archive.testzip()
        if damaged_member:
            raise ValueError(f"damaged workbook member: {damaged_member}")
        required = {"[Content_Types].xml", "xl/workbook.xml", "xl/_rels/workbook.xml.rels"}
        missing = required - set(archive.namelist())
        if missing:
            raise ValueError(f"missing workbook component(s): {', '.join(sorted(missing))}")
        workbook = ET.fromstring(archive.read("xl/workbook.xml"))
        relationships = ET.fromstring(archive.read("xl/_rels/workbook.xml.rels"))
        namespace = {"main": "http://schemas.openxmlformats.org/spreadsheetml/2006/main"}
        rel_targets = {
            rel.attrib["Id"]: rel.attrib["Target"]
            for rel in relationships
            if "Id" in rel.attrib and "Target" in rel.attrib
        }
        sheets = []
        for sheet in workbook.findall("main:sheets/main:sheet", namespace):
            name = sheet.attrib.get("name", "")
            relationship_id = sheet.attrib.get(
                "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}id"
            )
            target = rel_targets.get(relationship_id)
            if not name or not target:
                raise ValueError("worksheet is missing a name or workbook relationship")
            worksheet_path = (
                target.lstrip("/")
                if target.startswith("/")
                else posixpath.normpath(posixpath.join("xl", target))
            )
            if worksheet_path not in archive.namelist():
                raise ValueError(f"missing worksheet XML: {worksheet_path}")
            ET.fromstring(archive.read(worksheet_path))
            sheets.append(name)
        if not sheets:
            return {
                "audit_status": "WARNING",
                "audit_notes": "workbook has no worksheets",
                "sheet_names": "",
            }
        return {
            "audit_status": "PASSED",
            "audit_notes": "ZIP integrity and workbook/worksheet XML checked",
            "sheet_names": "|".join(sheets),
        }


def audit_pdf(path: Path) -> dict:
    from pypdf import PdfReader

    with path.open("rb") as stream:
        header = stream.read(8)
        stream.seek(max(0, path.stat().st_size - 4096))
        trailer = stream.read()
    if not header.startswith(b"%PDF-"):
        raise ValueError("missing PDF file signature")
    if b"%%EOF" not in trailer:
        raise ValueError("missing PDF end marker in final 4 KiB")
    reader = PdfReader(str(path), strict=False)
    page_count = len(reader.pages)
    if page_count == 0:
        raise ValueError("PDF has no pages")
    text_page_count = 0
    extraction_errors = 0
    for page in reader.pages:
        try:
            if (page.extract_text() or "").strip():
                text_page_count += 1
        except Exception:
            extraction_errors += 1
    notes = [f"PDF parsed; {page_count} pages; {text_page_count} pages contain extractable text"]
    if text_page_count < page_count:
        notes.append("some pages need visual/OCR review")
    if extraction_errors:
        notes.append(f"text extraction errors on {extraction_errors} page(s)")
    return {
        "audit_status": "WARNING" if text_page_count < page_count or extraction_errors else "PASSED",
        "audit_notes": "; ".join(notes),
        "pdf_version": header.decode("ascii", errors="replace").strip(),
        "page_count": page_count,
        "text_page_count": text_page_count,
        "text_extraction_errors": extraction_errors,
    }


def audit_file(path: Path, quick: bool = False) -> dict:
    row = {
        "relative_path": path.relative_to(ROOT).as_posix(),
        "extension": path.suffix.lower(),
        "size_bytes": path.stat().st_size,
        "sha256": sha256(path),
        "audit_status": "WARNING",
        "audit_notes": "",
    }
    if quick:
        row["audit_notes"] = "quick inventory only; content QA skipped"
        return row

    extension = path.suffix.lower()
    if extension in RASTER_EXTENSIONS:
        row.update(audit_raster(path))
    elif extension in VECTOR_EXTENSIONS:
        row.update(audit_vector(path))
    elif extension == ".csv":
        row.update(audit_csv(path))
    elif extension in {".xlsx", ".xlsm"}:
        row.update(audit_excel(path))
    elif extension == ".pdf":
        row.update(audit_pdf(path))
    elif extension == ".zip":
        with zipfile.ZipFile(path) as archive:
            damaged_member = archive.testzip()
        row["audit_status"] = "FAILED" if damaged_member else "PASSED"
        row["audit_notes"] = f"damaged ZIP member: {damaged_member}" if damaged_member else ""
    elif extension in SHAPEFILE_PART_EXTENSIONS and path.with_suffix(".shp").exists():
        row["audit_status"] = "PASSED"
        row["audit_notes"] = "shapefile component; geometry audited in matching .shp"
    else:
        row["audit_notes"] = "checksum recorded; content format not inspected"
    return row


def classify_raw_folders(rows: list[dict], root: Path = ROOT) -> list[dict]:
    expected = list(EXPECTED_RAW_DATASETS)
    raw_root = root / "raw"
    if raw_root.exists():
        expected.extend(
            sorted(
                child.name
                for child in raw_root.iterdir()
                if child.is_dir() and child.name not in expected
            )
        )
    result = []
    for folder in expected:
        matching = [
            row
            for row in rows
            if row["relative_path"].startswith(f"raw/{folder}/")
        ]
        if not matching:
            status = "NOT_ACQUIRED"
            notes = "no source files present"
        else:
            status = max(
                (row["audit_status"] for row in matching),
                key=lambda value: STATUS_RANK.get(value, 1),
            )
            notes = "; ".join(
                dict.fromkeys(row["audit_notes"] for row in matching if row["audit_notes"])
            )
        if folder in {"census2001", "census2011"} and matching:
            status = "WARNING" if status == "PASSED" else status
            coverage_note = (
                "partial coverage: Hyderabad and Rangareddy only; "
                "region-wide geography and crosswalk remain incomplete"
            )
            notes = "; ".join(value for value in (notes, coverage_note) if value)
        result.append(
            {
                "dataset_folder": f"raw/{folder}",
                "status": status,
                "file_count": len(matching),
                "files": "|".join(row["relative_path"] for row in matching),
                "notes": notes,
            }
        )
    return result


def write_csv(path: Path, rows: list[dict], fieldnames: list[str]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8-sig") as stream:
        writer = csv.DictWriter(stream, fieldnames=fieldnames, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--quick", action="store_true", help="inventory/checksum only; skip content QA"
    )
    args = parser.parse_args()
    paths = []
    for directory in DATA_DIRS:
        base = ROOT / directory
        if base.exists():
            paths.extend(
                path
                for path in base.rglob("*")
                if path.is_file() and path.name != ".gitkeep"
            )

    rows = []
    for path in sorted(paths):
        try:
            rows.append(audit_file(path, quick=args.quick))
        except Exception as error:
            rows.append(
                {
                    "relative_path": path.relative_to(ROOT).as_posix(),
                    "extension": path.suffix.lower(),
                    "size_bytes": path.stat().st_size,
                    "sha256": sha256(path),
                    "audit_status": "FAILED",
                    "audit_notes": f"{type(error).__name__}: {error}",
                }
            )

    folder_rows = classify_raw_folders(rows)
    status_counts = {
        status: sum(row["audit_status"] == status for row in rows)
        for status in STATUSES
    }
    dataset_status_counts = {
        status: sum(row["status"] == status for row in folder_rows)
        for status in STATUSES
    }
    summary = {
        "generated_utc": datetime.now(timezone.utc).isoformat(),
        "file_count": len(rows),
        "total_bytes": sum(row["size_bytes"] for row in rows),
        "status_counts": status_counts,
        "raw_dataset_status_counts": dataset_status_counts,
        "quick_inventory_only": args.quick,
    }
    metadata = ROOT / "metadata"
    write_csv(
        metadata / "file_inventory_sha256.csv",
        rows,
        sorted(
            {
                "relative_path",
                "extension",
                "size_bytes",
                "sha256",
                "audit_status",
                "audit_notes",
                *[key for row in rows for key in row],
            }
        ),
    )
    write_csv(
        metadata / "raw_data_audit.csv",
        folder_rows,
        ["dataset_folder", "status", "file_count", "files", "notes"],
    )
    (metadata / "qa_summary.json").write_text(
        json.dumps(summary, indent=2), encoding="utf-8"
    )
    print(json.dumps(summary, indent=2))
    print(f"Inventory: {metadata / 'file_inventory_sha256.csv'}")
    print(f"Raw data classification: {metadata / 'raw_data_audit.csv'}")


if __name__ == "__main__":
    main()

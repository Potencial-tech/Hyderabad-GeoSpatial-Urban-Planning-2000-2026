#!/usr/bin/env python3
"""Report code preflight and explicit data-readiness blockers."""
from __future__ import annotations

import argparse
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BOUNDARY_MANIFEST = ROOT / "metadata" / "boundary_certification.json"

BOUNDARY_FILES = {
    "HMDA_2008": "raw/boundaries/HMDA_2008_CERTIFIED.geojson",
    "HMR_2025": "raw/boundaries/HMR_2025_CERTIFIED.geojson",
}
REQUIRED_BOUNDARY_CHECKS = {
    "HMDA_2008": (
        "official_schedule_complete",
        "administrative_units_reconciled",
        "unique_geometry_matches_reviewed",
        "geometry_topology_valid",
        "area_reconciled",
    ),
    "HMR_2025": (
        "included_schedule_has_1355_unique_rows",
        "schedule_covers_104_mandals_and_11_districts",
        "unique_geometry_matches_reviewed",
        "36_excluded_villages_absent",
        "geometry_topology_valid",
        "area_reconciled",
    ),
}
DATASET_GROUPS = {
    "landsat": "raw/landsat",
    "census2001": "raw/census2001",
    "census2011": "raw/census2011",
    "tgrac_lulc": "raw/tgrac_lulc",
    "ghsl": "raw/ghsl",
    "sentinel2": "raw/sentinel2",
    "climate": "raw/climate",
    "osm": "raw/osm",
    "agency": "raw/agency",
}
CENSUS_COVERAGE_NOTE = (
    "Local source register currently covers Hyderabad and Rangareddy only; complete "
    "boundary-based district/settlement coverage and a reviewed crosswalk are outstanding."
)


def non_placeholder_files(folder: Path) -> list[Path]:
    if not folder.exists():
        return []
    return sorted(
        path for path in folder.rglob("*") if path.is_file() and path.name != ".gitkeep"
    )


def read_manifest() -> tuple[dict, str | None]:
    try:
        return json.loads(BOUNDARY_MANIFEST.read_text(encoding="utf-8")), None
    except FileNotFoundError:
        return {}, "boundary certification manifest is missing"
    except (OSError, json.JSONDecodeError) as error:
        return {}, f"boundary certification manifest is unreadable: {error}"


def boundary_gate(manifest: dict, manifest_error: str | None = None) -> tuple[dict, str]:
    versions = manifest.get("boundary_versions", {})
    results = {}
    for boundary_id, relative_path in BOUNDARY_FILES.items():
        entry = versions.get(boundary_id, {})
        checks = entry.get("checks", {})
        checks_passed = all(
            checks.get(check_name) is True
            for check_name in REQUIRED_BOUNDARY_CHECKS[boundary_id]
        )
        path = ROOT / relative_path
        file_present = path.is_file()
        certified = entry.get("status") == "CERTIFIED" and checks_passed and file_present
        if manifest_error:
            status = "BLOCKED_MANIFEST"
            note = manifest_error
        elif not file_present:
            status = "BLOCKED_NOT_ACQUIRED"
            note = f"required boundary file is missing: {relative_path}"
        elif not certified:
            status = "BLOCKED_CERTIFICATION"
            note = "manifest status or one or more mandatory certification checks are incomplete"
        else:
            status = "READY_CERTIFIED"
            note = "manifest, required checks, and named boundary file are present"
        results[boundary_id] = {
            "status": status,
            "manifest_status": entry.get("status", "NOT_CERTIFIED"),
            "file_present": file_present,
            "checks_passed": checks_passed,
            "geojson": relative_path,
            "note": note,
        }
    ready = all(item["status"] == "READY_CERTIFIED" for item in results.values())
    return results, "READY_CERTIFIED" if ready else "BLOCKED: one or more boundary versions are uncertified"


def dataset_readiness() -> dict:
    readiness = {}
    for group, relative_folder in DATASET_GROUPS.items():
        files = non_placeholder_files(ROOT / relative_folder)
        if not files:
            status = "BLOCKED_NOT_ACQUIRED"
            note = "no non-placeholder source files are present"
        elif group.startswith("census"):
            status = "BLOCKED_PARTIAL_COVERAGE"
            note = CENSUS_COVERAGE_NOTE
        else:
            status = "PRESENT_QA_PENDING"
            note = "files are present, but provenance/content QA and study-area coverage must pass"
        readiness[group] = {
            "status": status,
            "folder": relative_folder,
            "file_count": len(files),
            "files": [path.relative_to(ROOT).as_posix() for path in files],
            "note": note,
        }
    return readiness


def build_preflight() -> dict:
    manifest, manifest_error = read_manifest()
    boundaries, boundary_status = boundary_gate(manifest, manifest_error)
    datasets = dataset_readiness()
    blocked_groups = [
        name for name, item in datasets.items() if item["status"] != "READY_FOR_ANALYSIS"
    ]
    blocked_boundaries = [
        name for name, item in boundaries.items() if item["status"] != "READY_CERTIFIED"
    ]
    return {
        "preflight_status": "PASS",
        "preflight_note": "code preflight executed; empirical data are not required for this check",
        "dataset_groups": datasets,
        "boundary_versions": boundaries,
        "boundary_gate": boundary_status,
        "data_gate": (
            "READY_FOR_ANALYSIS"
            if not blocked_groups and not blocked_boundaries
            else "BLOCKED: required empirical inputs or coverage are incomplete"
        ),
        "blocked_dataset_groups": blocked_groups,
        "blocked_boundary_versions": blocked_boundaries,
        "empirical_analysis_run": False,
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--preflight", action="store_true", help="report code preflight and data readiness")
    parser.add_argument("--derive-indices", action="store_true", help="derive indices from validated scenes")
    args = parser.parse_args()
    if args.derive_indices:
        parser.error(
            "index derivation is unavailable until sensor band mapping, scale/offset, masks, scene metadata, "
            "and a certified AOI are implemented; see docs/ANALYSIS_PROTOCOL.md"
        )
    summary = build_preflight()
    output = ROOT / "metadata" / "analysis_preflight.json"
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(json.dumps(summary, indent=2))
    print("\nNo empirical analysis was run.")


if __name__ == "__main__":
    main()

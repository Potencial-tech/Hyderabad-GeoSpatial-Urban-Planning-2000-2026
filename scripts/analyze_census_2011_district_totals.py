#!/usr/bin/env python3
"""Derive transparent descriptive indicators from published 2011 PCA totals.

This analysis reports the Hyderabad and Rangareddy 2011 district totals only.
It does not estimate population or indicators for either HMDA/HMR boundary.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import os
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MPLCONFIGDIR = ROOT / "outputs" / "reports" / ".matplotlib"
MPLCONFIGDIR.mkdir(parents=True, exist_ok=True)
os.environ["MPLCONFIGDIR"] = str(MPLCONFIGDIR)

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from openpyxl import load_workbook

SOURCE_LOG = ROOT / "metadata" / "census_acquisition_log.csv"
OUTPUT_TABLE = ROOT / "outputs" / "tables" / "census_2011_district_profile.csv"
OUTPUT_FIGURE = ROOT / "outputs" / "figures" / "census_2011_district_profile.png"
OUTPUT_RUN = ROOT / "outputs" / "reports" / "census_2011_district_analysis_run.json"

SOURCES = {
    "Hyderabad": {
        "district_code": "536",
        "source_file": "DDW_PCA2805_2011_MDDS with UI.xlsx",
    },
    "Rangareddy": {
        "district_code": "537",
        "source_file": "DDW_PCA2806_2011_MDDS with UI.xlsx",
    },
}
REQUIRED_FIELDS = (
    "District",
    "Name",
    "Level",
    "TRU",
    "No_HH",
    "TOT_P",
    "TOT_M",
    "TOT_F",
    "P_06",
    "M_06",
    "F_06",
    "P_SC",
    "P_ST",
    "P_LIT",
    "M_LIT",
    "F_LIT",
    "P_ILL",
    "TOT_WORK_P",
    "MAINWORK_P",
    "MARGWORK_P",
    "NON_WORK_P",
)
ARITHMETIC_CHECKS = (
    ("sex_totals_sum_to_population", "TOT_M", "TOT_F", "TOT_P"),
    ("age_0_6_sex_totals_sum", "M_06", "F_06", "P_06"),
    ("literacy_totals_sum_to_population", "P_LIT", "P_ILL", "TOT_P"),
    ("worker_status_totals_sum_to_population", "TOT_WORK_P", "NON_WORK_P", "TOT_P"),
    ("main_and_marginal_workers_sum", "MAINWORK_P", "MARGWORK_P", "TOT_WORK_P"),
)


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def load_source_register() -> dict[str, dict[str, str]]:
    if not SOURCE_LOG.is_file():
        return {}
    with SOURCE_LOG.open("r", newline="", encoding="utf-8-sig") as stream:
        return {row["original_filename"]: row for row in csv.DictReader(stream)}


def read_published_total(path: Path, expected_name: str, expected_code: str) -> dict:
    workbook = load_workbook(path, read_only=True, data_only=True)
    candidates = []
    for sheet in workbook.worksheets:
        rows = sheet.iter_rows(values_only=True)
        headers = ["" if value is None else str(value).strip() for value in next(rows, ())]
        indexes = {name: index for index, name in enumerate(headers) if name}
        missing = sorted(set(REQUIRED_FIELDS) - set(indexes))
        if missing:
            continue
        for values in rows:
            record = {
                name: values[index] if index < len(values) else None
                for name, index in indexes.items()
            }
            if str(record.get("Level", "")).strip() == "DISTRICT" and str(
                record.get("TRU", "")
            ).strip() == "Total":
                candidates.append(record)
    if len(candidates) != 1:
        raise ValueError(
            f"expected one DISTRICT/Total record in {path.name}; found {len(candidates)}"
        )
    row = candidates[0]
    if str(row.get("Name", "")).strip() != expected_name:
        raise ValueError(f"district name mismatch in {path.name}: {row.get('Name')!r}")
    if str(row.get("District", "")).strip() != expected_code:
        raise ValueError(f"district code mismatch in {path.name}: {row.get('District')!r}")
    for field in REQUIRED_FIELDS:
        value = row.get(field)
        if value is None or not isinstance(value, (int, float)) and field not in {
            "Name",
            "District",
            "Level",
            "TRU",
        }:
            raise ValueError(f"missing or non-numeric Census value for {field} in {path.name}")
    return row


def derive_metrics(row: dict, source_file: str, source_url: str, source_sha256: str) -> dict:
    total_population = int(row["TOT_P"])
    total_workers = int(row["TOT_WORK_P"])
    seven_plus_population = total_population - int(row["P_06"])
    if seven_plus_population <= 0 or int(row["No_HH"]) <= 0:
        raise ValueError("population aged 7+ and household counts must be positive")

    checks = {
        name: int(row[left]) + int(row[right]) == int(row[total])
        for name, left, right, total in ARITHMETIC_CHECKS
    }
    if not all(checks.values()):
        failed = [name for name, passed in checks.items() if not passed]
        raise ValueError(f"published totals failed arithmetic checks: {failed}")

    return {
        "census_year": 2011,
        "district_code_2011": str(row["District"]),
        "district_name_2011": str(row["Name"]),
        "spatial_unit": "2011 Census district",
        "spatial_scope_note": "Not an estimate for HMDA 2008 or HMR 2025",
        "source_level": "DISTRICT",
        "source_tru": "Total",
        "households": int(row["No_HH"]),
        "population": total_population,
        "male_population": int(row["TOT_M"]),
        "female_population": int(row["TOT_F"]),
        "population_age_0_6": int(row["P_06"]),
        "scheduled_caste_population": int(row["P_SC"]),
        "scheduled_tribe_population": int(row["P_ST"]),
        "literate_population": int(row["P_LIT"]),
        "literate_males": int(row["M_LIT"]),
        "literate_females": int(row["F_LIT"]),
        "illiterate_population": int(row["P_ILL"]),
        "total_workers": total_workers,
        "main_workers": int(row["MAINWORK_P"]),
        "marginal_workers": int(row["MARGWORK_P"]),
        "non_workers": int(row["NON_WORK_P"]),
        "mean_household_size_persons": total_population / int(row["No_HH"]),
        "female_per_1000_males": int(row["TOT_F"]) / int(row["TOT_M"]) * 1000,
        "female_population_share_pct": int(row["TOT_F"]) / total_population * 100,
        "population_age_0_6_share_pct": int(row["P_06"]) / total_population * 100,
        "literacy_rate_age_7_plus_pct": int(row["P_LIT"]) / seven_plus_population * 100,
        "male_literacy_rate_age_7_plus_pct": int(row["M_LIT"])
        / (int(row["TOT_M"]) - int(row["M_06"]))
        * 100,
        "female_literacy_rate_age_7_plus_pct": int(row["F_LIT"])
        / (int(row["TOT_F"]) - int(row["F_06"]))
        * 100,
        "worker_participation_total_population_pct": total_workers / total_population * 100,
        "main_workers_share_of_workers_pct": int(row["MAINWORK_P"]) / total_workers * 100,
        "scheduled_caste_share_pct": int(row["P_SC"]) / total_population * 100,
        "scheduled_tribe_share_pct": int(row["P_ST"]) / total_population * 100,
        "source_file": source_file,
        "source_url": source_url,
        "source_sha256": source_sha256,
        "method": "Direct DISTRICT/Total PCA row; rates recomputed from published counts",
        "source_resolution": "District; administrative vintage 2011",
        "run_id": "",
        "arithmetic_checks_json": json.dumps(checks, sort_keys=True),
    }


def make_run_id(rows: list[dict]) -> str:
    material = "|".join(
        f"{row['district_code_2011']}:{row['source_sha256']}" for row in rows
    )
    material += "|analyze_census_2011_district_totals:v1"
    return f"CENSUS2011-DISTRICT-{hashlib.sha256(material.encode()).hexdigest()[:12]}"


def write_figure(rows: list[dict], run_id: str) -> None:
    names = [row["district_name_2011"] for row in rows]
    colors = ["#315b7d", "#d18d35"]
    fig, axes = plt.subplots(1, 2, figsize=(13, 7))
    x = range(len(rows))

    pop = [row["population"] / 1_000_000 for row in rows]
    bars = axes[0].bar([i - 0.18 for i in x], pop, width=0.34, color=colors, label="Population (millions)")
    hh = [row["households"] / 1_000 for row in rows]
    household_axis = axes[0].twinx()
    bars_hh = household_axis.bar(
        [i + 0.18 for i in x],
        hh,
        width=0.34,
        color=["#82a9c6", "#e5bd7c"],
        label="Households (thousands)",
    )
    axes[0].set_xticks(list(x), names)
    axes[0].set_ylabel("Population (millions)")
    household_axis.set_ylabel("Households (thousands)")
    axes[0].set_title("Published district totals")
    axes[0].legend(
        [bars, bars_hh], [bars.get_label(), bars_hh.get_label()], frameon=False, loc="upper left"
    )
    axes[0].grid(axis="y", alpha=0.2)
    for bar, row in zip(bars, rows):
        axes[0].annotate(
            f"{row['population'] / 1_000_000:.2f}M",
            (bar.get_x() + bar.get_width() / 2, bar.get_height()),
            xytext=(0, 3),
            textcoords="offset points",
            ha="center",
            fontsize=8,
        )
    for bar, row in zip(bars_hh, rows):
        axes[0].annotate(
            f"{row['households'] / 1_000:.0f}k",
            (bar.get_x() + bar.get_width() / 2, bar.get_height()),
            xytext=(0, 3),
            textcoords="offset points",
            ha="center",
            fontsize=8,
        )

    metrics = (
        ("literacy_rate_age_7_plus_pct", "Literacy, age 7+"),
        ("female_population_share_pct", "Female population share"),
        ("population_age_0_6_share_pct", "Population age 0–6"),
        ("worker_participation_total_population_pct", "Workers / total population"),
    )
    width = 0.18
    for metric_index, (key, label) in enumerate(metrics):
        values = [row[key] for row in rows]
        offset = (metric_index - (len(metrics) - 1) / 2) * width
        axes[1].bar([i + offset for i in x], values, width=width, label=label)
        for i, value in enumerate(values):
            axes[1].annotate(
                f"{value:.1f}",
                (i + offset, value),
                xytext=(0, 2),
                textcoords="offset points",
                ha="center",
                fontsize=7,
                rotation=90,
            )
    axes[1].set_xticks(list(x), names)
    axes[1].set_ylabel("Percent")
    axes[1].set_ylim(0, 90)
    axes[1].set_title("Derived rates from district totals")
    legend_handles, legend_labels = axes[1].get_legend_handles_labels()
    fig.legend(
        legend_handles,
        legend_labels,
        frameon=False,
        fontsize=8,
        loc="upper center",
        bbox_to_anchor=(0.75, 0.93),
        ncol=2,
    )
    axes[1].grid(axis="y", alpha=0.2)
    fig.suptitle(
        "Census of India 2011 Primary Census Abstract",
        fontsize=14,
        weight="bold",
        y=0.99,
    )
    fig.text(
        0.5,
        0.01,
        "Source: official PCA DISTRICT/Total rows. Resolution: 2011 districts. "
        f"Method: direct counts and ratio calculations. Run: {run_id}. "
        "Not an HMDA/HMR population estimate.",
        ha="center",
        fontsize=8,
    )
    fig.tight_layout(rect=(0, 0.06, 1, 0.84))
    OUTPUT_FIGURE.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(OUTPUT_FIGURE, dpi=180, bbox_inches="tight")
    plt.close(fig)


def run_analysis() -> dict:
    register = load_source_register()
    derived_rows = []
    input_records = []
    for district_name, source in SOURCES.items():
        path = ROOT / "raw" / "census2011" / source["source_file"]
        if not path.is_file():
            raise FileNotFoundError(f"required local source file is missing: {path}")
        log = register.get(source["source_file"], {})
        actual_hash = sha256(path)
        if actual_hash != log.get("sha256"):
            raise ValueError(f"source checksum does not match acquisition log: {source['source_file']}")
        row = read_published_total(path, district_name, source["district_code"])
        derived_rows.append(
            derive_metrics(row, source["source_file"], log.get("download_url", ""), actual_hash)
        )
        input_records.append(
            {
                "relative_path": path.relative_to(ROOT).as_posix(),
                "sha256": actual_hash,
                "source_url": log.get("download_url", ""),
                "source_retrieval_date": log.get("download_date", ""),
                "row_selector": "Level=DISTRICT and TRU=Total",
                "district_code": source["district_code"],
            }
        )

    run_id = make_run_id(derived_rows)
    for row in derived_rows:
        row["run_id"] = run_id
    OUTPUT_TABLE.parent.mkdir(parents=True, exist_ok=True)
    with OUTPUT_TABLE.open("w", newline="", encoding="utf-8-sig") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(derived_rows[0]))
        writer.writeheader()
        writer.writerows(derived_rows)
    write_figure(derived_rows, run_id)

    run = {
        "run_id": run_id,
        "run_utc": datetime.now(timezone.utc).isoformat(),
        "status": "PASS_DESCRIPTIVE_2011_DISTRICT_TOTALS_ONLY",
        "empirical_scope": "2011 district totals for Hyderabad (536) and Rangareddy (537)",
        "not_estimated": [
            "HMDA 2008 population or density",
            "HMR 2025 population or density",
            "2001-to-2011 change",
            "settlement-level spatial patterns",
        ],
        "inputs": input_records,
        "outputs": [
            {
                "path": OUTPUT_TABLE.relative_to(ROOT).as_posix(),
                "sha256": sha256(OUTPUT_TABLE),
                "kind": "derived descriptive table",
            },
            {
                "path": OUTPUT_FIGURE.relative_to(ROOT).as_posix(),
                "sha256": sha256(OUTPUT_FIGURE),
                "kind": "district comparison figure",
            },
        ],
        "spatial_resolution": "2011 Census districts",
        "method": "Direct DISTRICT/Total rows; rates recomputed from source counts; arithmetic identities checked",
        "arithmetic_checks_passed": True,
        "interpretation_limit": "The 2011 district geographies are not equivalent to either metropolitan boundary version.",
    }
    OUTPUT_RUN.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT_RUN.write_text(json.dumps(run, indent=2), encoding="utf-8")
    print(json.dumps(run, indent=2))
    return run


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--run", action="store_true", help="derive the 2011 district comparison table and figure")
    args = parser.parse_args()
    if not args.run:
        parser.error("pass --run to execute the analysis")
    run_analysis()


if __name__ == "__main__":
    main()

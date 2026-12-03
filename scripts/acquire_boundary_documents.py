#!/usr/bin/env python3
"""Acquire and checksum official Hyderabad metropolitan boundary orders."""
from __future__ import annotations

import argparse
import csv
import hashlib
from datetime import datetime, timezone
from pathlib import Path

import requests
from pypdf import PdfReader

ROOT = Path(__file__).resolve().parents[1]
DESTINATION = ROOT / "raw" / "boundaries" / "source_documents"
INVENTORY = ROOT / "metadata" / "boundary_source_inventory.csv"
SOURCES = (
    {
        "source_id": "HMDA_GO_570_2008",
        "provider": "Hyderabad Metropolitan Development Authority",
        "url": "https://www.hmda.gov.in/wp-content/uploads/2020/07/OT8.pdf",
        "original_filename": "OT8.pdf",
        "relative_path": "raw/boundaries/source_documents/OT8.pdf",
        "legal_reference": "G.O.Ms.No.570 MA&UD, 2008-08-25",
    },
    {
        "source_id": "TELANGANA_GO_68_2025",
        "provider": "Government of Telangana, BuildNow GO portal",
        "url": "https://tg-bn-website-assets.flowwlabs.tech/GOs-and-ACTs/G.O.Ms.No.68_HMDA_EXPANSION_GO_12-03-2025.pdf",
        "original_filename": "G.O.Ms.No.68_HMDA_EXPANSION_GO_12-03-2025.pdf",
        "relative_path": "raw/boundaries/source_documents/G.O.Ms.No.68_HMDA_EXPANSION_GO_12-03-2025.pdf",
        "legal_reference": "G.O.Ms.No.68 MA&UD, 2025-03-12",
    },
)
RIGHTS_NOTE = (
    "Official government order. No explicit reuse licence was located; retain source attribution "
    "and do not redistribute the PDF until reuse terms are confirmed."
)


def checksum(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def acquire_source(source: dict, session: requests.Session) -> dict:
    path = ROOT / source["relative_path"]
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists():
        with path.open("rb") as stream:
            if stream.read(5) != b"%PDF-":
                raise ValueError(f"existing file is not a PDF; refusing to overwrite: {path}")
        reader = PdfReader(str(path), strict=False)
        return {
            **source,
            "retrieved_utc": "previously_present",
            "final_url": source["url"],
            "content_type": "existing local PDF",
            "size_bytes": path.stat().st_size,
            "sha256": checksum(path),
            "page_count": len(reader.pages),
            "rights_note": RIGHTS_NOTE,
        }

    temporary = path.with_name(path.name + ".part")
    response = session.get(source["url"], stream=True, timeout=(30, 180))
    response.raise_for_status()
    try:
        with temporary.open("wb") as stream:
            for chunk in response.iter_content(chunk_size=1024 * 1024):
                if chunk:
                    stream.write(chunk)
        with temporary.open("rb") as stream:
            if stream.read(5) != b"%PDF-":
                raise ValueError(f"source did not return a PDF: {response.url}")
        reader = PdfReader(str(temporary), strict=False)
        page_count = len(reader.pages)
        if page_count == 0:
            raise ValueError("downloaded PDF has no pages")
        temporary.replace(path)
    finally:
        response.close()

    return {
        **source,
        "retrieved_utc": datetime.now(timezone.utc).isoformat(),
        "final_url": response.url,
        "content_type": response.headers.get("Content-Type", ""),
        "size_bytes": path.stat().st_size,
        "sha256": checksum(path),
        "page_count": page_count,
        "rights_note": RIGHTS_NOTE,
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--download", action="store_true", help="download official PDF sources")
    args = parser.parse_args()
    if not args.download:
        parser.error("pass --download to retrieve the listed public legal-source documents")

    session = requests.Session()
    session.headers["User-Agent"] = "Hyderabad-GeoSpatial-Research/1.0 (source acquisition)"
    rows = [acquire_source(source, session) for source in SOURCES]
    INVENTORY.parent.mkdir(parents=True, exist_ok=True)
    fields = [
        "source_id",
        "provider",
        "legal_reference",
        "url",
        "final_url",
        "original_filename",
        "relative_path",
        "retrieved_utc",
        "content_type",
        "page_count",
        "size_bytes",
        "sha256",
        "rights_note",
    ]
    with INVENTORY.open("w", newline="", encoding="utf-8-sig") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)
    for row in rows:
        print(
            f"{row['source_id']}: {row['page_count']} pages, {row['size_bytes']} bytes, "
            f"sha256={row['sha256']} -> {ROOT / row['relative_path']}"
        )
    print(f"Source inventory: {INVENTORY}")


if __name__ == "__main__":
    main()

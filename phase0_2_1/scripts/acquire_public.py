#!/usr/bin/env python3
"""Search certified Hyderabad AOIs and download selected, resumable COG assets."""
import argparse
import csv
import json
import re
import time
from datetime import date, datetime, timezone
from email.utils import parsedate_to_datetime
from pathlib import Path
from urllib.parse import unquote, urlparse

import planetary_computer
import requests
from pystac_client import Client

SCRIPT_ROOT = Path(__file__).resolve().parents[1]
CONSOLIDATED_ROOT = SCRIPT_ROOT.parent
ROOT = (
    CONSOLIDATED_ROOT
    if (CONSOLIDATED_ROOT / "scripts" / "audit_project.py").is_file()
    else SCRIPT_ROOT
)
STAC = "https://planetarycomputer.microsoft.com/api/stac/v1"
COLLECTIONS = {
    "landsat-c2-l2": ("landsat-c2-l2", "landsat"),
    "sentinel-2-l2a": ("sentinel-2-l2a", "sentinel2"),
}
REQUIRED_QA_ASSETS = {
    "landsat-c2-l2": ("qa_pixel", "qa_radsat"),
    "sentinel-2-l2a": ("SCL",),
}
BOUNDARY_CHECKS = {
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
MAX_DOWNLOAD_ATTEMPTS = 5


def identify_certified_boundary(path):
    """Require the AOI to be an explicitly certified file in the project manifest."""
    path = Path(path).resolve()
    try:
        relative_path = path.relative_to(ROOT).as_posix()
    except ValueError as error:
        raise ValueError("AOI must be inside this project workspace") from error
    manifest_path = ROOT / "metadata" / "boundary_certification.json"
    try:
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as error:
        raise ValueError(f"boundary certification manifest unavailable: {error}") from error

    for boundary_id, required_checks in BOUNDARY_CHECKS.items():
        entry = manifest.get("boundary_versions", {}).get(boundary_id, {})
        if entry.get("geojson") != relative_path:
            continue
        checks = entry.get("checks", {})
        if entry.get("status") != "CERTIFIED":
            raise ValueError(f"{boundary_id} is not marked CERTIFIED in the manifest")
        if not all(checks.get(name) is True for name in required_checks):
            raise ValueError(f"{boundary_id} has incomplete mandatory checks")
        if not path.is_file():
            raise ValueError(f"certified AOI file is missing: {relative_path}")
        return boundary_id
    raise ValueError(
        "AOI must match a certified boundary path recorded in metadata/boundary_certification.json"
    )


def read_aoi(path):
    """Return exact AOI geometry (not its bounding box) in EPSG:4326."""
    import geopandas as gpd

    boundary_id = identify_certified_boundary(path)
    frame = gpd.read_file(path)
    if frame.empty or frame.crs is None:
        raise ValueError("certified AOI has no features or a missing CRS")
    geometry = frame.geometry
    if geometry.isna().any() or geometry.is_empty.any() or not geometry.is_valid.all():
        raise ValueError("certified AOI contains null, empty, or invalid geometry")
    geom = frame.to_crs(4326).geometry.unary_union.__geo_interface__
    return boundary_id, geom


def log_event(row):
    path = ROOT / "logs" / "acquisition_log.csv"
    path.parent.mkdir(parents=True, exist_ok=True)
    exists = path.exists()
    with path.open("a", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(
            stream,
            fieldnames=[
                "timestamp_utc",
                "source",
                "item_id",
                "action",
                "status",
                "details",
            ],
        )
        if not exists:
            writer.writeheader()
        writer.writerow(row)


def retry_delay(response, attempt):
    retry_after = getattr(response, "headers", {}).get("Retry-After")
    if retry_after:
        try:
            return max(0.0, min(float(retry_after), 120.0))
        except ValueError:
            try:
                retry_at = parsedate_to_datetime(retry_after)
                return max(
                    0.0,
                    min(
                        (retry_at - datetime.now(timezone.utc)).total_seconds(),
                        120.0,
                    ),
                )
            except (TypeError, ValueError, OverflowError):
                pass
    return min(float(2 ** (attempt - 1)), 30.0)


def download_asset(
    url,
    target,
    session=requests,
    max_attempts=MAX_DOWNLOAD_ATTEMPTS,
    sleep=time.sleep,
):
    """Download through a .part file, resuming with HTTP Range and exponential backoff."""
    target = Path(target)
    target.parent.mkdir(parents=True, exist_ok=True)
    partial = target.with_name(target.name + ".part")
    last_error = None

    for attempt in range(1, max_attempts + 1):
        offset = partial.stat().st_size if partial.exists() else 0
        headers = {"Range": f"bytes={offset}-"} if offset else {}
        response = None
        try:
            response = session.get(
                url, stream=True, headers=headers, timeout=120
            )
            if response.status_code == 416 and offset:
                partial.unlink(missing_ok=True)
                last_error = IOError("server rejected resume range; restarting asset")
                continue
            response.raise_for_status()

            append = offset > 0 and response.status_code == 206
            expected_length = response.headers.get("Content-Length")
            expected_length = int(expected_length) if expected_length else None
            received = 0
            with partial.open("ab" if append else "wb") as stream:
                for chunk in response.iter_content(chunk_size=1024 * 1024):
                    if chunk:
                        stream.write(chunk)
                        received += len(chunk)
            if expected_length is not None and received != expected_length:
                raise IOError(
                    f"incomplete response body: received {received} of {expected_length} bytes"
                )
            partial.replace(target)
            return target
        except Exception as error:
            last_error = error
            status_code = getattr(getattr(error, "response", None), "status_code", None)
            if status_code is not None and status_code < 500 and status_code not in (408, 429):
                raise
            if attempt >= max_attempts:
                break
            delay = retry_delay(response, attempt)
            sleep(delay)
        finally:
            if response is not None:
                response.close()
    raise RuntimeError(
        f"asset download failed after {max_attempts} attempts; partial file retained at {partial}: {last_error}"
    ) from last_error


def is_cog_asset(asset):
    href = asset.href
    media_type = (asset.media_type or "").lower()
    suffix = Path(urlparse(href).path).suffix.lower()
    return suffix in {".tif", ".tiff"} and (
        not media_type or "tiff" in media_type or "geotiff" in media_type
    )


def safe_filename(value):
    return re.sub(r"[^A-Za-z0-9._-]+", "_", value).strip("._") or "asset"


def download_selected_assets(collection, item, asset_keys, destination):
    required = REQUIRED_QA_ASSETS[collection]
    signed_item = planetary_computer.sign(item)
    missing_qa = [key for key in required if key not in signed_item.assets]
    if missing_qa:
        details = f"required QA assets missing: {','.join(missing_qa)}"
        log_event(
            {
                "timestamp_utc": datetime.now(timezone.utc).isoformat(),
                "source": collection,
                "item_id": item.id,
                "action": "DOWNLOAD_SELECTED_ASSETS",
                "status": "FAILED",
                "details": details,
            }
        )
        print(f"Skipping {item.id}: {details}")
        return

    selected = list(dict.fromkeys([*asset_keys, *required]))
    destination.mkdir(parents=True, exist_ok=True)
    for key in selected:
        if key not in signed_item.assets:
            print(f"Skipping missing asset {key} in {item.id}")
            continue
        asset = signed_item.assets[key]
        if not is_cog_asset(asset):
            print(f"Skipping non-COG asset {key} in {item.id}")
            continue
        name = unquote(Path(urlparse(asset.href).path).name)
        target = destination / f"{safe_filename(key)}_{safe_filename(name)}"
        if target.exists():
            continue
        try:
            download_asset(asset.href, target)
            log_event(
                {
                    "timestamp_utc": datetime.now(timezone.utc).isoformat(),
                    "source": collection,
                    "item_id": item.id,
                    "action": f"DOWNLOAD_{key}",
                    "status": "DOWNLOADED",
                    "details": str(target.relative_to(ROOT)),
                }
            )
        except Exception as error:
            log_event(
                {
                    "timestamp_utc": datetime.now(timezone.utc).isoformat(),
                    "source": collection,
                    "item_id": item.id,
                    "action": f"DOWNLOAD_{key}",
                    "status": "FAILED",
                    "details": repr(error),
                }
            )
            print(f"Download failed for {item.id} {key}: {error}")


def item_record(collection, item):
    props = item.properties
    asset_metadata = {
        key: {
            "href": asset.href,
            "type": asset.media_type,
            "roles": asset.roles,
            "title": asset.title,
        }
        for key, asset in item.assets.items()
    }
    return {
        "collection": collection,
        "id": item.id,
        "datetime": props.get("datetime"),
        "cloud_cover": props.get("eo:cloud_cover"),
        "platform": props.get("platform"),
        "instruments": props.get("instruments"),
        "processing_level": props.get("processing:level"),
        "proj:epsg": props.get("proj:epsg"),
        "proj:shape": props.get("proj:shape"),
        "bbox": item.bbox,
        "assets": asset_metadata,
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--aoi", required=True, help="certified boundary GeoJSON in raw/boundaries/")
    parser.add_argument(
        "--collections",
        nargs="+",
        default=["landsat-c2-l2", "sentinel-2-l2a"],
        choices=sorted(COLLECTIONS),
    )
    parser.add_argument("--start", default="2000-01-01")
    parser.add_argument("--end", default=date.today().isoformat())
    parser.add_argument("--max-items", type=int, default=300)
    parser.add_argument("--cloud-max", type=float, default=30)
    parser.add_argument(
        "--months",
        type=int,
        nargs="+",
        default=[11, 12, 1, 2],
        help="seasonal months to include; defaults to November through February",
    )
    parser.add_argument(
        "--download-assets",
        nargs="*",
        default=[],
        help="explicit COG keys to download; required QA assets are added automatically",
    )
    args = parser.parse_args()
    if args.max_items < 1:
        parser.error("--max-items must be positive")
    if not args.months or any(month < 1 or month > 12 for month in args.months):
        parser.error("--months must contain calendar months from 1 to 12")
    try:
        boundary_id, aoi_geometry = read_aoi(args.aoi)
    except Exception as error:
        parser.error(str(error))

    client = Client.open(STAC)
    output = ROOT / "metadata" / "stac_items.jsonl"
    output.parent.mkdir(parents=True, exist_ok=True)
    selected_count = 0
    counts = {}
    with output.open("w", encoding="utf-8") as stream:
        for name in args.collections:
            collection, folder = COLLECTIONS[name]
            search = client.search(
                collections=[collection],
                intersects=aoi_geometry,
                datetime=f"{args.start}T00:00:00Z/{args.end}T23:59:59Z",
                max_items=args.max_items,
            )
            candidates = list(search.items())
            items = sorted(
                candidates,
                key=lambda item: item.properties.get("datetime") or "",
            )
            selected = []
            for item in items:
                properties = item.properties
                cloud_cover = properties.get("eo:cloud_cover")
                acquired = properties.get("datetime")
                try:
                    month = datetime.fromisoformat(acquired.replace("Z", "+00:00")).month
                except (AttributeError, ValueError):
                    continue
                if month not in args.months or cloud_cover is None or cloud_cover > args.cloud_max:
                    continue
                selected.append(item)
                record = item_record(collection, item)
                record["certified_boundary"] = boundary_id
                record["season_months"] = sorted(set(args.months))
                record["cloud_max"] = args.cloud_max
                stream.write(json.dumps(record) + "\n")
                selected_count += 1
                log_event(
                    {
                        "timestamp_utc": datetime.now(timezone.utc).isoformat(),
                        "source": collection,
                        "item_id": item.id,
                        "action": "STAC_SEARCH",
                        "status": "METADATA_FOUND",
                        "details": str(acquired),
                    }
                )
                if args.download_assets:
                    destination = ROOT / "raw" / folder / item.id
                    download_selected_assets(
                        collection, item, args.download_assets, destination
                    )
            counts[collection] = {
                "candidate_items": len(candidates),
                "seasonal_cloud_screened_items": len(selected),
            }
            print(
                f"{collection}: {len(selected)} seasonal, cloud-screened items "
                f"from {len(candidates)} candidates"
            )

    summary = {
        "generated_utc": datetime.now(timezone.utc).isoformat(),
        "certified_boundary": boundary_id,
        "aoi_path": Path(args.aoi).resolve().relative_to(ROOT).as_posix(),
        "date_range": [args.start, args.end],
        "months": sorted(set(args.months)),
        "cloud_cover_max_percent": args.cloud_max,
        "asset_keys_requested": args.download_assets,
        "required_qa_asset_keys": REQUIRED_QA_ASSETS,
        "collections": counts,
        "selected_item_count": selected_count,
        "manifest": str(output.relative_to(ROOT)),
    }
    (ROOT / "metadata" / "stac_search_summary.json").write_text(
        json.dumps(summary, indent=2), encoding="utf-8"
    )
    print(f"Wrote {selected_count} records to {output}")


if __name__ == "__main__":
    main()

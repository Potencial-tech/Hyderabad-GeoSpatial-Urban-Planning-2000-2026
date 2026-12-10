import csv
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def test_catalog_has_unique_ids_and_https():
    rows=list(csv.DictReader((ROOT/"config/dataset_catalog.csv").open(encoding="utf-8-sig")))
    ids=[r["dataset_id"] for r in rows]
    assert len(rows)>=25
    assert len(ids)==len(set(ids))
    assert all(r["source_url"].startswith("https://") for r in rows)
def test_lakeer_download_rows_have_geojson_urls():
    rows=list(csv.DictReader((ROOT/"config/dataset_catalog.csv").open(encoding="utf-8-sig")))
    lakeer=[r for r in rows if r["dataset_id"].startswith("HYD-LKR-")]
    assert len(lakeer)>=10
    assert all(r["format"]=="GeoJSON" and r["download_method"]=="direct_https" for r in lakeer)

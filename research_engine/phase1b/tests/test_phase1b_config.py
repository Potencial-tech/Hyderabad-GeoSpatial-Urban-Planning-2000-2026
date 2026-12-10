import csv
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
def test_boundary_source_register():
    rows=list(csv.DictReader((ROOT/"phase1b/config/boundary_sources.csv").open(encoding="utf-8-sig")))
    assert len(rows)>=10
    assert len({r["source_id"] for r in rows})==len(rows)
    assert all(r["service_or_document_url"].startswith("https://") for r in rows)
def test_hmr_2025_exclusion_list_has_36_rows():
    rows=list(csv.DictReader((ROOT/"phase1b/config/hmr_2025_excluded_36.csv").open(encoding="utf-8-sig")))
    assert len(rows)==36
    assert all(r["district"] and r["mandal"] and r["village"] for r in rows)
def test_templates_are_explicitly_unpopulated():
    for fn in ["hmda_2008_village_schedule_TEMPLATE.csv","hmr_2025_village_schedule_TEMPLATE.csv"]:
        rows=list(csv.DictReader((ROOT/"phase1b/config"/fn).open(encoding="utf-8-sig")))
        assert rows[0]["schedule_status"]=="TEMPLATE_ONLY"

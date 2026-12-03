import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

from scripts import run_analysis


class RunAnalysisPreflightTests(unittest.TestCase):
    def test_preflight_succeeds_when_datasets_and_boundaries_are_missing(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            metadata = root / "metadata"
            metadata.mkdir()
            manifest = metadata / "boundary_certification.json"
            manifest.write_text(json.dumps({"boundary_versions": {}}), encoding="utf-8")

            with (
                patch.object(run_analysis, "ROOT", root),
                patch.object(run_analysis, "BOUNDARY_MANIFEST", manifest),
                patch.object(sys, "argv", ["run_analysis.py", "--preflight"]),
            ):
                run_analysis.main()

            report = json.loads((metadata / "analysis_preflight.json").read_text(encoding="utf-8"))
            self.assertEqual(report["preflight_status"], "PASS")
            self.assertEqual(report["data_gate"], "BLOCKED: required empirical inputs or coverage are incomplete")
            self.assertEqual(report["dataset_groups"]["landsat"]["status"], "BLOCKED_NOT_ACQUIRED")
            self.assertEqual(report["boundary_versions"]["HMDA_2008"]["status"], "BLOCKED_NOT_ACQUIRED")
            self.assertEqual(report["boundary_versions"]["HMR_2025"]["status"], "BLOCKED_NOT_ACQUIRED")

    def test_present_census_files_are_not_reported_as_analysis_ready(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            metadata = root / "metadata"
            metadata.mkdir()
            raw_census = root / "raw" / "census2001"
            raw_census.mkdir(parents=True)
            (raw_census / "sample.pdf").write_bytes(b"source")
            manifest = metadata / "boundary_certification.json"
            manifest.write_text(json.dumps({"boundary_versions": {}}), encoding="utf-8")

            with (
                patch.object(run_analysis, "ROOT", root),
                patch.object(run_analysis, "BOUNDARY_MANIFEST", manifest),
                patch.object(sys, "argv", ["run_analysis.py", "--preflight"]),
            ):
                run_analysis.main()

            report = json.loads((metadata / "analysis_preflight.json").read_text(encoding="utf-8"))
            census = report["dataset_groups"]["census2001"]
            self.assertEqual(census["status"], "BLOCKED_PARTIAL_COVERAGE")
            self.assertEqual(census["file_count"], 1)
            self.assertIn("crosswalk", census["note"])


if __name__ == "__main__":
    unittest.main()

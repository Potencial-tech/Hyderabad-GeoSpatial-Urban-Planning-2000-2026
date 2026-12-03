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
            self.assertEqual(report["data_gate"], "NO_SOURCE_DATA_FILES")
            self.assertTrue(report["boundary_gate"].startswith("BLOCKED:"))
            self.assertEqual(report["certified_boundary_geojsons"], 0)
            self.assertTrue(all(value == 0 for key, value in report.items() if key.endswith("_files")))


if __name__ == "__main__":
    unittest.main()

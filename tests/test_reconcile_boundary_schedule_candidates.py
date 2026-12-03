import csv
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from scripts import reconcile_boundary_schedule_candidates as reconcile


class CandidateMatchTests(unittest.TestCase):
    def run_match(self, schedule_rows, candidates):
        temp_dir = tempfile.TemporaryDirectory()
        self.addCleanup(temp_dir.cleanup)
        output = Path(temp_dir.name) / "matches.csv"
        with patch.object(reconcile, "ROOT", Path(temp_dir.name)):
            summary = reconcile.match_schedule(
                schedule_rows,
                candidates,
                "candidate_id",
                "mandal",
                "village",
                output,
            )
        with output.open("r", newline="", encoding="utf-8-sig") as stream:
            rows = list(csv.DictReader(stream))
        return summary, rows

    def test_normalized_exact_pair_is_candidate_only(self):
        summary, rows = self.run_match(
            [{"mandal": "Mandal-A", "village": "Old Town"}],
            [
                {
                    "candidate_id": "17",
                    "mandal": "mandal a",
                    "village": "Old-Town",
                }
            ],
        )

        self.assertEqual(summary["match_status_counts"], {"EXACT_PAIR_UNIQUE_CANDIDATE": 1})
        self.assertEqual(rows[0]["candidate_ids"], "17")
        self.assertEqual(rows[0]["fuzzy_matching_used"], "False")
        self.assertEqual(rows[0]["boundary_certified"], "False")

    def test_similar_names_do_not_fuzzy_match_and_duplicate_pairs_are_ambiguous(self):
        summary, rows = self.run_match(
            [
                {"mandal": "Mandal A", "village": "Greenfield East"},
                {"mandal": "Mandal A", "village": "Old Town"},
            ],
            [
                {"candidate_id": "1", "mandal": "Mandal A", "village": "Greenfield"},
                {"candidate_id": "2", "mandal": "Mandal A", "village": "Old Town"},
                {"candidate_id": "3", "mandal": "Mandal A", "village": "Old-Town"},
            ],
        )

        self.assertEqual(
            summary["match_status_counts"],
            {
                "NO_EXACT_MANDAL_VILLAGE_CANDIDATE": 1,
                "AMBIGUOUS_EXACT_MANDAL_VILLAGE_PAIR": 1,
            },
        )
        self.assertEqual(rows[0]["candidate_match_status"], "NO_EXACT_MANDAL_VILLAGE_CANDIDATE")
        self.assertEqual(rows[1]["candidate_match_status"], "AMBIGUOUS_EXACT_MANDAL_VILLAGE_PAIR")
        self.assertEqual(rows[1]["boundary_certified"], "False")


if __name__ == "__main__":
    unittest.main()

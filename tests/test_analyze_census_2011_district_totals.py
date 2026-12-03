import unittest

from scripts.analyze_census_2011_district_totals import derive_metrics


class CensusDistrictTotalsTests(unittest.TestCase):
    def source_row(self):
        return {
            "District": "536",
            "Name": "Hyderabad",
            "Level": "DISTRICT",
            "TRU": "Total",
            "No_HH": 100,
            "TOT_P": 500,
            "TOT_M": 250,
            "TOT_F": 250,
            "P_06": 50,
            "M_06": 25,
            "F_06": 25,
            "P_SC": 100,
            "P_ST": 10,
            "P_LIT": 360,
            "M_LIT": 190,
            "F_LIT": 170,
            "P_ILL": 140,
            "TOT_WORK_P": 200,
            "MAINWORK_P": 150,
            "MARGWORK_P": 50,
            "NON_WORK_P": 300,
        }

    def test_derives_literacy_using_population_age_seven_plus(self):
        row = self.source_row()
        metrics = derive_metrics(row, "source.xlsx", "https://example.invalid/source", "sha256")
        self.assertAlmostEqual(metrics["literacy_rate_age_7_plus_pct"], 80.0)
        self.assertAlmostEqual(metrics["female_per_1000_males"], 1000.0)
        self.assertAlmostEqual(metrics["mean_household_size_persons"], 5.0)

    def test_rejects_arithmetic_inconsistency(self):
        row = self.source_row()
        row["TOT_F"] = 249
        with self.assertRaisesRegex(ValueError, "arithmetic checks"):
            derive_metrics(row, "source.xlsx", "https://example.invalid/source", "sha256")


if __name__ == "__main__":
    unittest.main()

"""Unit tests for HeapMetrics dashboard presentation helpers."""

import unittest

from HeapMetrics.dashboard import area_statistics, number, quality_summary


class DashboardTests(unittest.TestCase):
    @staticmethod
    def areas(valid, cut, fill, footprint):
        return area_statistics(
            {
                "valid_area_m2": valid,
                "cut_area_m2": cut,
                "fill_area_m2": fill,
                "footprint_m2": footprint,
            }
        )

    def test_cut_only(self):
        self.assertEqual(
            self.areas(100, 100, 0, 100),
            {"zero_area_m2": 0, "area_delta_m2": 0, "area_delta_pct": 0},
        )

    def test_fill_only(self):
        self.assertEqual(
            self.areas(100, 0, 100, 100),
            {"zero_area_m2": 0, "area_delta_m2": 0, "area_delta_pct": 0},
        )

    def test_mixed_area_distribution(self):
        self.assertEqual(self.areas(100, 60, 25, 100)["zero_area_m2"], 15)

    def test_identical_areas(self):
        result = self.areas(80, 0, 0, 80)
        self.assertEqual(result["zero_area_m2"], 80)
        self.assertEqual(result["area_delta_m2"], 0)
        self.assertEqual(result["area_delta_pct"], 0)

    def test_positive_area_discrepancy(self):
        result = self.areas(105, 80, 10, 100)
        self.assertEqual(result["area_delta_m2"], 5)
        self.assertEqual(result["area_delta_pct"], 5)

    def test_negative_area_discrepancy(self):
        result = self.areas(95, 80, 10, 100)
        self.assertEqual(result["area_delta_m2"], -5)
        self.assertEqual(result["area_delta_pct"], -5)

    def test_zero_footprint(self):
        result = self.areas(0, 0, 0, 0)
        self.assertEqual(result["area_delta_m2"], 0)
        self.assertIsNone(result["area_delta_pct"])

    def test_floating_point_clamp(self):
        result = self.areas(0.3, 0.1, 0.2, 0.3)
        self.assertEqual(result["zero_area_m2"], 0.0)

    def test_missing_area_values(self):
        for values, expected in (
            ((None, 1, 1, 10), (None, None, None)),
            ((10, None, 1, 10), (None, 0, 0)),
            ((10, 1, None, 10), (None, 0, 0)),
            ((10, 1, 1, None), (8, None, None)),
        ):
            with self.subTest(values=values):
                result = self.areas(*values)
                self.assertEqual(
                    (
                        result["zero_area_m2"],
                        result["area_delta_m2"],
                        result["area_delta_pct"],
                    ),
                    expected,
                )

    def test_assignment_reference_areas(self):
        result = self.areas(7821.869648658526, 7200.839848139862, 0, 7821.598206199706)
        self.assertAlmostEqual(result["zero_area_m2"], 621.0298005186642)
        self.assertAlmostEqual(result["area_delta_m2"], 0.2714424588202746)
        self.assertAlmostEqual(result["area_delta_pct"], 0.0034704219222756634)

    def test_number_formatting(self):
        for value, decimals, expected in (
            (None, 2, "N/A"),
            (1234.567, 2, "1,234.57"),
            (-1234.5, 1, "-1,234.5"),
            (1.23456, 4, "1.2346"),
            (-0.0, 2, "0.00"),
            (-0.001, 2, "0.00"),
            (0, 0, "0"),
        ):
            with self.subTest(value=value, decimals=decimals):
                self.assertEqual(number(value, decimals), expected)

    def test_quality_summary_mixed(self):
        rows = [
            {"qc_status": "OK"},
            {"qc_status": "PARTIAL"},
            {"qc_status": "NO VALID DATA"},
            {"qc_status": "OK"},
        ]
        self.assertEqual(
            quality_summary(rows, {"qc_status": "PARTIAL"}),
            "4 heaps | 2 OK | 1 partial | 1 without valid data | Aggregate: PARTIAL",
        )

    def test_quality_summary_empty(self):
        self.assertEqual(
            quality_summary([], {"qc_status": "NO VALID DATA"}),
            "0 heaps | 0 OK | 0 partial | "
            "0 without valid data | Aggregate: NO VALID DATA",
        )


if __name__ == "__main__":
    unittest.main()

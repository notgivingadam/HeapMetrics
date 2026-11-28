"""Synthetic regression tests for the pure NumPy volume engine."""

import unittest

import numpy as np

from HeapMetrics.volume_core import calculate


class VolumeCoreTests(unittest.TestCase):
    def measure(self, differences, area=1.0):
        """Measure known differences against a zero reference surface."""
        heap = np.asarray(differences, dtype=np.float64)
        return calculate(heap, np.zeros_like(heap), np.ones(heap.shape, bool), area)

    def assert_volumes(self, result, cut, fill, net):
        for key, expected in zip(
            ("cut_m3", "fill_m3", "net_m3"), (cut, fill, net), strict=True
        ):
            self.assertAlmostEqual(
                result[key], expected, delta=1e-12 * max(1, abs(expected))
            )

    def assert_no_valid_data(self, result, valid, sampled):
        self.assertEqual(result["valid_pixels"], 0)
        self.assertEqual(result["sampled_pixels"], sampled)
        self.assertEqual(result["valid_area_m2"], 0)
        self.assertEqual(result["cut_area_m2"], 0)
        self.assertEqual(result["fill_area_m2"], 0)
        self.assertFalse(valid.any())
        for key in ("cut_m3", "fill_m3", "net_m3", "mean_dh_m", "min_dh_m", "max_dh_m"):
            self.assertIsNone(result[key])

    def test_all_positive(self):
        result, valid = self.measure([1, 2, 3])
        self.assert_volumes(result, 6, 0, 6)
        self.assertTrue(valid.all())

    def test_all_negative(self):
        result, _ = self.measure([-1, -2, -3])
        self.assert_volumes(result, 0, 6, -6)

    def test_mixed_two_dimensional(self):
        heap = np.array([[12, 15, 8], [10, 14, 7], [11, 10, 13]])
        result, valid = calculate(heap, np.full((3, 3), 10), np.ones((3, 3), bool), 1.0)
        self.assert_volumes(result, 15, 5, 10)
        self.assertEqual(result["valid_pixels"], 9)
        self.assertTrue(valid.all())

    def test_all_zero(self):
        result, _ = self.measure([0, 0, 0])
        self.assert_volumes(result, 0, 0, 0)
        self.assertEqual(result["valid_area_m2"], 3)
        self.assertEqual(result["mean_dh_m"], 0)

    def test_single_positive(self):
        result, _ = self.measure([3], 2.0)
        self.assert_volumes(result, 6, 0, 6)

    def test_single_negative(self):
        result, _ = self.measure([-3], 2.0)
        self.assert_volumes(result, 0, 6, -6)

    def test_single_zero(self):
        result, _ = self.measure([0], 2.0)
        self.assert_volumes(result, 0, 0, 0)
        self.assertEqual(result["valid_pixels"], 1)

    def test_empty_array(self):
        result, valid = self.measure([])
        self.assert_no_valid_data(result, valid, 0)

    def test_completely_masked(self):
        heap = np.ma.array([4, 5], mask=[True, True])
        result, valid = calculate(heap, np.zeros(2), np.ones(2, bool), 1.0)
        self.assert_no_valid_data(result, valid, 2)

    def test_partial_masks_and_polygon(self):
        heap = np.ma.array([5, 9, 7, 8, 1], mask=[0, 1, 0, 0, 0])
        base = np.ma.array([2, 0, 0, 0, 3], mask=[0, 0, 1, 0, 0])
        inside = np.array([1, 1, 1, 0, 1], bool)
        result, valid = calculate(heap, base, inside, 2.0)
        np.testing.assert_array_equal(valid, [True, False, False, False, True])
        self.assertEqual(result["sampled_pixels"], 4)
        self.assertEqual(result["valid_pixels"], 2)
        self.assert_volumes(result, 6, 4, 2)

    def test_nan_in_either_raster(self):
        result, valid = calculate(
            np.array([np.nan, 3, 4]), np.array([0, np.nan, 1]), np.ones(3, bool), 1.0
        )
        np.testing.assert_array_equal(valid, [False, False, True])
        self.assert_volumes(result, 3, 0, 3)

    def test_positive_infinity(self):
        result, valid = calculate(
            np.array([np.inf, 2, 3]), np.array([0, np.inf, 1]), np.ones(3, bool), 1.0
        )
        np.testing.assert_array_equal(valid, [False, False, True])
        self.assert_volumes(result, 2, 0, 2)

    def test_negative_infinity(self):
        result, valid = calculate(
            np.array([-np.inf, 2, 1]), np.array([0, -np.inf, 3]), np.ones(3, bool), 1.0
        )
        np.testing.assert_array_equal(valid, [False, False, True])
        self.assert_volumes(result, 0, 2, -2)

    def test_zero_pixel_area(self):
        with self.assertRaisesRegex(ValueError, "Pixel area must be positive"):
            self.measure([1], 0)

    def test_negative_and_nonfinite_pixel_area(self):
        for area in (-1, np.nan, np.inf, -np.inf):
            with (
                self.subTest(area=area),
                self.assertRaisesRegex(ValueError, "Pixel area must be positive"),
            ):
                self.measure([1], area)

    def test_fractional_pixel_area(self):
        result, _ = self.measure([4, -2, 0], 0.125)
        self.assert_volumes(result, 0.5, 0.25, 0.25)
        self.assertEqual(result["valid_area_m2"], 0.375)

    def test_large_differences(self):
        result, _ = self.measure([1e12, -2e12, 3e12], 0.5)
        self.assert_volumes(result, 2e12, 1e12, 1e12)

    def test_small_differences(self):
        result, _ = self.measure([2e-12, -1e-12], 0.25)
        for key, expected in (
            ("cut_m3", 5e-13),
            ("fill_m3", 2.5e-13),
            ("net_m3", 2.5e-13),
        ):
            self.assertAlmostEqual(result[key], expected, delta=1e-25)

    def test_elevation_statistics(self):
        result, _ = self.measure([-3, 0, 2, 5])
        self.assertEqual(result["min_dh_m"], -3)
        self.assertEqual(result["max_dh_m"], 5)
        self.assertEqual(result["mean_dh_m"], 1)

    def test_area_distribution(self):
        result, _ = self.measure([1, -1, 0, 2, 0], 2.0)
        self.assertEqual(result["valid_area_m2"], 10)
        self.assertEqual(result["cut_area_m2"], 4)
        self.assertEqual(result["fill_area_m2"], 2)
        zero_area = (
            result["valid_area_m2"] - result["cut_area_m2"] - result["fill_area_m2"]
        )
        self.assertEqual(zero_area, 4)

    def test_shape_mismatch(self):
        for base, inside in (
            (np.zeros(3), np.ones(2, bool)),
            (np.zeros(2), np.ones((1, 2), bool)),
        ):
            with (
                self.subTest(base=base.shape, inside=inside.shape),
                self.assertRaisesRegex(ValueError, "Array shapes must match"),
            ):
                calculate(np.ones(2), base, inside, 1.0)

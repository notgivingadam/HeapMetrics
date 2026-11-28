"""Regression tests for measurement conversions and display labels."""

import unittest

from HeapMetrics.units import AREA, DEFAULT, LENGTH, VOLUME, convert, display_key


class UnitConversionTests(unittest.TestCase):
    def test_default_si_units(self):
        self.assertEqual(DEFAULT, ("m", "m²", "m³"))
        for key in ("mean_dh_m", "footprint_m2", "net_m3"):
            with self.subTest(key=key):
                self.assertEqual(convert(key, 12.5, DEFAULT), 12.5)

    def test_length_metres_to_feet(self):
        for key in ("min_dh_m", "mean_dh_m", "max_dh_m"):
            with self.subTest(key=key):
                self.assertAlmostEqual(
                    convert(key, 1, ("ft", "m²", "m³")), 3.280839895013123
                )

    def test_other_length_units(self):
        expected = {"m": 1.0, "cm": 100.0, "yd": 1.093613298337708}
        self.assertEqual(set(LENGTH), set(expected) | {"ft"})
        for unit, factor in expected.items():
            with self.subTest(unit=unit):
                self.assertAlmostEqual(
                    convert("mean_dh_m", 1, (unit, "m²", "m³")), factor
                )

    def test_area_square_feet(self):
        for key in ("footprint_m2", "valid_area_m2", "cut_area_m2", "fill_area_m2"):
            with self.subTest(key=key):
                self.assertAlmostEqual(
                    convert(key, 1, ("m", "ft²", "m³")), 10.763910416709722
                )

    def test_other_area_units(self):
        expected = {
            "m²": 1.0,
            "yd²": 1.1959900463010802,
            "ha": 0.0001,
            "acre": 0.0002471053814671653,
            "km²": 0.000001,
        }
        self.assertEqual(set(AREA), set(expected) | {"ft²"})
        for unit, factor in expected.items():
            with self.subTest(unit=unit):
                self.assertAlmostEqual(
                    convert("valid_area_m2", 1, ("m", unit, "m³")),
                    factor,
                    delta=abs(factor) * 1e-12,
                )

    def test_volume_cubic_feet(self):
        for key in ("cut_m3", "fill_m3", "net_m3"):
            with self.subTest(key=key):
                self.assertAlmostEqual(
                    convert(key, 1, ("m", "m²", "ft³")), 35.31466672148859
                )

    def test_other_volume_units(self):
        expected = {"m³": 1.0, "yd³": 1.307950619314392, "L": 1000.0}
        self.assertEqual(set(VOLUME), set(expected) | {"ft³"})
        for unit, factor in expected.items():
            with self.subTest(unit=unit):
                self.assertAlmostEqual(convert("net_m3", 1, ("m", "m²", unit)), factor)

    def test_zero_and_negative_values(self):
        units = ("cm", "ha", "L")
        for key, factor in (
            ("min_dh_m", 100.0),
            ("area_delta_m2", 0.0001),
            ("net_m3", 1000.0),
        ):
            with self.subTest(key=key):
                self.assertEqual(convert(key, 0, units), 0)
                self.assertAlmostEqual(convert(key, -2, units), -2 * factor)

    def test_missing_measurements(self):
        for key in ("mean_dh_m", "valid_area_m2", "net_m3", "coverage_pct"):
            with self.subTest(key=key):
                self.assertIsNone(convert(key, None, ("ft", "acre", "L")))

    def test_display_keys_and_unscaled_fields(self):
        for unit in LENGTH:
            self.assertEqual(
                display_key("mean_dh_m", (unit, "m²", "m³")), f"mean_dh_{unit}"
            )
        for unit in AREA:
            self.assertEqual(
                display_key("footprint_m2", ("m", unit, "m³")), f"footprint_{unit}"
            )
        for unit in VOLUME:
            self.assertEqual(display_key("net_m3", ("m", "m²", unit)), f"net_{unit}")
        units = ("ft", "acre", "L")
        for key, value in (
            ("valid_pixels", 42),
            ("sampled_pixels", 50),
            ("coverage_pct", 84.0),
            ("area_delta_pct", -0.25),
            ("extent_coverage_pct", 100.0),
        ):
            with self.subTest(key=key):
                self.assertEqual(display_key(key, units), key)
                self.assertEqual(convert(key, value, units), value)

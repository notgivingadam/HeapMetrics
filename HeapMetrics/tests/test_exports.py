"""Export integrity tests that do not require a running QGIS application."""

import copy
import csv
import json
import tempfile
import unittest
from pathlib import Path

from HeapMetrics.export_manager import (
    create_export_folder,
    export_snapshot,
    report_html,
)


class ExportTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.output = self.root / "output"
        self.output.mkdir()
        row = {
            "heap_id": "0",
            "cut_m3": 4.0,
            "fill_m3": 1.0,
            "net_m3": 3.0,
            "footprint_m2": 10.0,
            "valid_pixels": 10,
            "coverage_pct": 100.0,
            "qc_status": "OK",
        }
        other = {**row, "heap_id": "2", "cut_m3": 6.0, "net_m3": 5.0}
        self.snapshot = {
            "rows": [row, other],
            "total": {
                **row,
                "heap_id": "TOTAL (union)",
                "cut_m3": 10.0,
                "fill_m3": 2.0,
                "net_m3": 8.0,
                "footprint_m2": 20.0,
                "valid_pixels": 20,
            },
            "metadata": {"Version": "0.9.1", "Source": "Synthetic fixture"},
            "log": ["Analysis complete"],
        }

    @staticmethod
    def read_csv(path):
        with path.open(encoding="utf-8-sig", newline="") as stream:
            return list(csv.DictReader(stream))

    def test_csv_records_and_aggregate(self):
        folder = export_snapshot(self.snapshot, self.output, ["CSV"])
        rows = self.read_csv(folder / "heap_volumes.csv")
        total = self.read_csv(folder / "aggregate.csv")
        self.assertEqual([r["heap_id"] for r in rows], ["0", "2"])
        self.assertEqual(len(total), 1)
        for actual, expected in zip(
            rows + total,
            self.snapshot["rows"] + [self.snapshot["total"]],
            strict=True,
        ):
            self.assertEqual(actual["heap_id"], expected["heap_id"])
            for key, label in (
                ("cut_m3", "cut_m³"),
                ("fill_m3", "fill_m³"),
                ("net_m3", "net_m³"),
            ):
                self.assertEqual(float(actual[label]), expected[key])
            self.assertEqual(int(actual["valid_pixels"]), expected["valid_pixels"])
            self.assertEqual(actual["qc_status"], expected["qc_status"])
        self.assertFalse((folder / "summary.json").exists())

    def test_json_preserves_si_values_and_metadata(self):
        self.snapshot["units"] = ("ft", "ft²", "ft³")
        folder = export_snapshot(self.snapshot, self.output, ["JSON"])
        result = json.loads((folder / "summary.json").read_text(encoding="utf-8"))
        for key in ("rows", "total", "metadata", "log"):
            self.assertEqual(result[key], self.snapshot[key])
        self.assertEqual(result["stored_units"], ["m", "m²", "m³"])
        self.assertEqual(result["display_units"], ["ft", "ft²", "ft³"])
        self.assertFalse((folder / "heap_volumes.csv").exists())

    def test_csv_display_unit_conversion(self):
        self.snapshot["units"] = ("cm", "ha", "L")
        folder = export_snapshot(self.snapshot, self.output, ["CSV", "JSON"])
        row = self.read_csv(folder / "heap_volumes.csv")[0]
        self.assertEqual(float(row["cut_L"]), 4000.0)
        self.assertEqual(float(row["fill_L"]), 1000.0)
        self.assertEqual(float(row["net_L"]), 3000.0)
        self.assertAlmostEqual(float(row["footprint_ha"]), 0.001)
        self.assertEqual(int(row["valid_pixels"]), 10)
        self.assertEqual(float(row["coverage_pct"]), 100.0)
        result = json.loads((folder / "summary.json").read_text(encoding="utf-8"))
        self.assertEqual(result["rows"][0]["cut_m3"], 4.0)

    def test_missing_values_and_html_escaping(self):
        self.snapshot["rows"][0]["net_m3"] = None
        self.snapshot["metadata"]["Source"] = "<unsafe>&"
        self.snapshot["log"].append("<script>alert(1)</script>")
        folder = export_snapshot(self.snapshot, self.output, ["CSV", "JSON", "HTML"])
        self.assertEqual(self.read_csv(folder / "heap_volumes.csv")[0]["net_m³"], "")
        result = json.loads((folder / "summary.json").read_text(encoding="utf-8"))
        self.assertIsNone(result["rows"][0]["net_m3"])
        html = (folder / "report.html").read_text(encoding="utf-8")
        self.assertIn("N/A", html)
        self.assertIn("&lt;unsafe&gt;&amp;", html)
        self.assertIn("&lt;script&gt;alert(1)&lt;/script&gt;", html)
        self.assertNotIn("<script>alert(1)</script>", html)
        self.assertIn("Aggregate volumes (polygon union)", html)
        self.assertIn("data:image/png;base64,", html)
        self.assertEqual(html, report_html(self.snapshot))

    def test_unique_output_folders(self):
        first = create_export_folder(self.output)
        second = create_export_folder(self.output)
        self.assertNotEqual(first, second)
        self.assertTrue(first.is_dir())
        self.assertTrue(second.is_dir())

    def test_invalid_destination_and_empty_formats(self):
        with self.assertRaisesRegex(ValueError, "existing output directory"):
            export_snapshot(self.snapshot, self.root / "missing", ["JSON"])
        with self.assertRaisesRegex(ValueError, "at least one export format"):
            export_snapshot(self.snapshot, self.output, [])
        self.assertEqual(list(self.output.iterdir()), [])

    def test_missing_spatial_source(self):
        for kind in ("GeoTIFF", "GeoPackage"):
            with (
                self.subTest(kind=kind),
                self.assertRaisesRegex(ValueError, "Spatial files unavailable"),
            ):
                export_snapshot(self.snapshot, self.output, [kind])
        self.assertEqual(list(self.output.iterdir()), [])

    def test_spatial_files_copied_byte_for_byte(self):
        source = self.root / "source"
        source.mkdir()
        # Opaque fixture bytes test copying, not geospatial file validity.
        files = {
            "difference.tif": b"raster fixture",
            "heap_volumes.gpkg": b"vector fixture",
        }
        for name, content in files.items():
            (source / name).write_bytes(content)
        self.snapshot["folder"] = source
        folder = export_snapshot(self.snapshot, self.output, ["GeoTIFF", "GeoPackage"])
        for name, content in files.items():
            self.assertEqual((folder / name).read_bytes(), content)
            self.assertEqual((source / name).read_bytes(), content)

    def test_failed_export_removes_partial_outputs(self):
        self.snapshot["rows"][0]["cut_m3"] = float("nan")
        with self.assertRaises(ValueError):
            export_snapshot(self.snapshot, self.output, ["CSV", "JSON"])
        self.assertEqual(list(self.output.iterdir()), [])

    def test_snapshot_unchanged_and_export_log(self):
        before = copy.deepcopy(self.snapshot)
        messages = []
        folder = export_snapshot(
            self.snapshot, self.output, ["CSV", "JSON", "HTML"], on_log=messages.append
        )
        self.assertEqual(self.snapshot, before)
        log = (folder / "processing_log.txt").read_text(encoding="utf-8")
        self.assertIn("Analysis complete", log)
        self.assertIn("Saved summary.json", log)
        self.assertIn("Saved report.html", log)
        self.assertIn("SUCCESS: Export completed.", log)
        self.assertIn("Saved summary.json", messages)


if __name__ == "__main__":
    unittest.main()

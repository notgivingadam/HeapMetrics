"""Run from the directory containing HeapMetrics:

python -m unittest discover -s HeapMetrics/tests
"""

import tempfile
import unittest
from pathlib import Path

import numpy as np

from HeapMetrics.export_manager import create_export_folder, export_snapshot
from HeapMetrics.logger import ProcessingLog, log_html
from HeapMetrics.volume_core import calculate


class Tests(unittest.TestCase):
    def test_mixed(self):
        r, v = calculate(
            np.array([[4.0, 1.0, 2.0]]),
            np.array([[2.0, 3.0, 2.0]]),
            np.ones((1, 3), bool),
            2.0,
        )
        self.assertEqual((r["cut_m3"], r["fill_m3"], r["net_m3"]), (4.0, 4.0, 0.0))

    def test_mask(self):
        r, v = calculate(
            np.ma.array([5.0, 9.0, np.nan, 7.0], mask=[0, 1, 0, 0]),
            np.zeros(4),
            np.array([1, 1, 1, 0], bool),
            1.0,
        )
        self.assertEqual(r["valid_pixels"], 1)
        self.assertEqual(r["cut_m3"], 5.0)

    def test_empty(self):
        r, _ = calculate(np.ones(1), np.zeros(1), np.zeros(1, bool), 1.0)
        self.assertIsNone(r["net_m3"])

    def test_invalid_area(self):
        with self.assertRaises(ValueError):
            calculate(np.ones(1), np.ones(1), np.ones(1, bool), 0)

    def test_logger(self):
        log = ProcessingLog()
        log("STEP 01 — <input>")
        self.assertIn("&lt;input&gt;", log_html(log.lines))
        self.assertIn("<b", log_html(log.lines))

    def test_exports(self):
        with tempfile.TemporaryDirectory() as d:
            row = {"heap_id": "1", "cut_m3": 4.0, "fill_m3": 0.0, "net_m3": 4.0}
            snap = {
                "rows": [row],
                "total": row,
                "metadata": {},
                "log": ["Analysis complete"],
            }
            out = export_snapshot(snap, d, ["CSV", "JSON", "HTML"])
            self.assertTrue(
                all(
                    (out / n).is_file()
                    for n in [
                        "heap_volumes.csv",
                        "aggregate.csv",
                        "summary.json",
                        "report.html",
                        "processing_log.txt",
                    ]
                )
            )
            self.assertIn("Saved report.html", (out / "processing_log.txt").read_text())
            self.assertNotEqual(out, create_export_folder(d))

    def test_missing_spatial(self):
        with tempfile.TemporaryDirectory() as d:
            with self.assertRaises(ValueError):
                export_snapshot({"log": []}, d, ["GeoTIFF"])
            self.assertEqual(list(Path(d).iterdir()), [])

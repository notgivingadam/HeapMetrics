"""Native QGIS/GDAL input validation tests using temporary synthetic data."""

import tempfile
import unittest
from pathlib import Path

try:
    from osgeo import gdal, osr
    from qgis.core import (
        QgsApplication,
        QgsFeature,
        QgsGeometry,
        QgsRasterLayer,
        QgsVectorLayer,
    )
except ImportError:
    HAS_QGIS = False
else:
    HAS_QGIS = True
    from HeapMetrics.validator import validate


@unittest.skipUnless(HAS_QGIS, "Requires native QGIS and GDAL Python runtime")
class ValidatorTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = None
        if QgsApplication.instance() is None:
            cls.app = QgsApplication([], False)
            cls.app.initQgis()

    @classmethod
    def tearDownClass(cls):
        if cls.app is not None:
            cls.app.exitQgis()

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.heap = self.raster("heap")
        self.base = self.raster("base")
        self.polygons = self.vector()
        self.addCleanup(self.release_layers)

    def release_layers(self):
        self.polygons = self.base = self.heap = None

    def raster(
        self,
        name,
        width=10,
        height=10,
        epsg=32644,
        transform=(500000, 1, 0, 3000000, 0, -1),
        scale=1,
    ):
        path = self.root / f"{name}.tif"
        ds = gdal.GetDriverByName("GTiff").Create(
            str(path), width, height, 1, gdal.GDT_Float32
        )
        self.assertIsNotNone(ds)
        crs = osr.SpatialReference()
        crs.ImportFromEPSG(epsg)
        ds.SetProjection(crs.ExportToWkt())
        ds.SetGeoTransform(transform)
        band = ds.GetRasterBand(1)
        band.Fill(10)
        band.SetNoDataValue(-32767)
        band.SetScale(scale)
        band = None
        ds = None
        layer = QgsRasterLayer(str(path), name, "gdal")
        self.assertTrue(layer.isValid())
        return layer

    def vector(self, wkt=None):
        if wkt is None:
            wkt = (
                "POLYGON ((500001 2999999, 500004 2999999, "
                "500004 2999996, 500001 2999996, 500001 2999999))"
            )
        layer = QgsVectorLayer("Polygon?crs=EPSG:32644", "heaps", "memory")
        self.assertTrue(layer.isValid())
        feature = QgsFeature(layer.fields())
        feature.setGeometry(QgsGeometry.fromWkt(wkt))
        ok, _ = layer.dataProvider().addFeatures([feature])
        self.assertTrue(ok)
        layer.updateExtents()
        return layer

    def assert_rejected(self, expected, selected=False):
        lines, ok = validate(self.heap, self.base, self.polygons, selected)
        self.assertFalse(ok, "\n".join(lines))
        self.assertIn(expected, "\n".join(lines))

    def test_aligned_inputs(self):
        lines, ok = validate(self.heap, self.base, self.polygons)
        self.assertTrue(ok, "\n".join(lines))
        self.assertIn("Projected pixel area: 1 m²", lines)
        self.assertIn("INPUT CHECK PASSED (metadata and geometry only)", lines)

    def test_missing_inputs(self):
        for inputs in (
            (None, self.base, self.polygons),
            (self.heap, None, self.polygons),
            (self.heap, self.base, None),
        ):
            with self.subTest(inputs=inputs):
                lines, ok = validate(*inputs)
                self.assertFalse(ok)
                self.assertIn("Select three valid input layers", "\n".join(lines))

    def test_dimension_mismatch(self):
        self.base = self.raster("short", width=9)
        self.assert_rejected("Raster dimensions mismatch.")

    def test_resolution_mismatch(self):
        self.base = self.raster("coarse", transform=(500000, 2, 0, 3000000, 0, -2))
        self.assert_rejected("Raster grid transform mismatch.")

    def test_origin_mismatch(self):
        self.base = self.raster("shifted", transform=(500001, 1, 0, 3000000, 0, -1))
        self.assert_rejected("Raster grid transform mismatch.")

    def test_crs_mismatch(self):
        self.base = self.raster("other_crs", epsg=32645)
        self.assert_rejected("Raster CRS mismatch.")

    def test_geographic_crs(self):
        self.base = self.raster(
            "geographic", epsg=4326, transform=(88, 0.01, 0, 26, 0, -0.01)
        )
        self.assert_rejected("projected metre-based CRS required.")

    def test_rotated_raster(self):
        self.base = self.raster("rotated", transform=(500000, 1, 0.1, 3000000, 0, -1))
        self.assert_rejected("north-up, unrotated raster required.")

    def test_nondefault_scale(self):
        self.base = self.raster("scaled", scale=2)
        self.assert_rejected("non-default scale/offset not supported yet.")

    def test_empty_selection_and_recovery(self):
        self.assert_rejected("No polygon features in current selection.", True)
        self.polygons.selectAll()
        lines, ok = validate(self.heap, self.base, self.polygons, True)
        self.assertTrue(ok, "\n".join(lines))

    def test_outside_polygon(self):
        self.polygons = self.vector(
            "POLYGON ((500020 2999999, 500024 2999999, "
            "500024 2999996, 500020 2999996, 500020 2999999))"
        )
        self.assert_rejected("outside raster extent.")

    def test_partial_coverage_warning(self):
        self.polygons = self.vector(
            "POLYGON ((499999 2999999, 500004 2999999, "
            "500004 2999996, 499999 2999996, 499999 2999999))"
        )
        lines, ok = validate(self.heap, self.base, self.polygons)
        self.assertTrue(ok, "\n".join(lines))
        self.assertIn("partially outside raster extent.", "\n".join(lines))

    def test_invalid_polygon(self):
        self.polygons = self.vector(
            "POLYGON ((500001 2999999, 500004 2999996, "
            "500004 2999999, 500001 2999996, 500001 2999999))"
        )
        self.assert_rejected("empty or invalid geometry.")

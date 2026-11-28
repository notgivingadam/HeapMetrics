"""Native spatial integration tests for the HeapMetrics processing adapter."""

import tempfile
import unittest
from pathlib import Path

import numpy as np

try:
    from osgeo import gdal, osr
    from qgis.core import (
        QgsApplication,
        QgsCoordinateReferenceSystem,
        QgsCoordinateTransform,
        QgsFeature,
        QgsGeometry,
        QgsProject,
        QgsRasterLayer,
        QgsVectorLayer,
    )
except ImportError:
    HAS_QGIS = False
else:
    HAS_QGIS = True
    from HeapMetrics.processor import run_analysis
    from HeapMetrics.visualization import _difference


@unittest.skipUnless(HAS_QGIS, "Requires native QGIS and GDAL Python runtime")
class SpatialTests(unittest.TestCase):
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
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.gt = (500000, 1, 0, 3000000, 0, -1)
        self.layers = []
        self.addCleanup(self.layers.clear)

    def raster(self, name, values):
        path = self.root / f"{name}.tif"
        h, w = values.shape
        ds = gdal.GetDriverByName("GTiff").Create(str(path), w, h, 1, gdal.GDT_Float32)
        self.assertIsNotNone(ds)
        crs = osr.SpatialReference()
        crs.ImportFromEPSG(32644)
        ds.SetProjection(crs.ExportToWkt())
        ds.SetGeoTransform(self.gt)
        band = ds.GetRasterBand(1)
        band.SetNoDataValue(-32767)
        band.WriteArray(values)
        band = None
        ds = None
        layer = QgsRasterLayer(str(path), name, "gdal")
        self.assertTrue(layer.isValid())
        self.layers.append(layer)
        return layer

    def rectangle(self, x0, y0, x1, y1):
        x, dx, _, y, _, dy = self.gt
        points = [(x0, y0), (x1, y0), (x1, y1), (x0, y1), (x0, y0)]
        coords = ", ".join(f"{x + c * dx} {y + r * dy}" for c, r in points)
        return QgsGeometry.fromWkt(f"POLYGON (({coords}))")

    def vector(self, geometries, epsg=32644):
        layer = QgsVectorLayer(f"Polygon?crs=EPSG:{epsg}", "heaps", "memory")
        self.assertTrue(layer.isValid())
        for geom in geometries:
            feature = QgsFeature(layer.fields())
            feature.setGeometry(geom)
            ok, _ = layer.dataProvider().addFeatures([feature])
            self.assertTrue(ok)
        layer.updateExtents()
        self.layers.append(layer)
        return layer

    def inputs(self, geometries, heap_values=None, base_values=None):
        if heap_values is None:
            heap_values = np.full((4, 4), 12.0)
        if base_values is None:
            base_values = np.full((4, 4), 10.0)
        return (
            self.raster("heap", heap_values),
            self.raster("base", base_values),
            self.vector(geometries),
        )

    def assert_volume(self, row, pixels, cut, fill):
        self.assertEqual(row["valid_pixels"], pixels)
        self.assertAlmostEqual(row["cut_m3"], cut)
        self.assertAlmostEqual(row["fill_m3"], fill)
        self.assertAlmostEqual(row["net_m3"], cut - fill)

    def test_full_footprint(self):
        rows, total, _ = run_analysis(*self.inputs([self.rectangle(0, 0, 4, 4)]))
        self.assertEqual(len(rows), 1)
        self.assert_volume(total, 16, 32, 0)
        self.assertEqual(total["footprint_m2"], 16)
        self.assertEqual(total["qc_status"], "OK")

    def test_overlapping_polygon_union(self):
        inputs = self.inputs([self.rectangle(0, 0, 3, 3), self.rectangle(1, 1, 4, 4)])
        rows, total, _ = run_analysis(*inputs)
        for row in rows:
            self.assert_volume(row, 9, 18, 0)
        self.assertEqual(sum(row["cut_m3"] for row in rows), 36)
        self.assert_volume(total, 14, 28, 0)
        self.assertEqual(total["footprint_m2"], 14)

    def test_disjoint_polygon_union(self):
        inputs = self.inputs([self.rectangle(0, 0, 1, 2), self.rectangle(3, 2, 4, 4)])
        rows, total, _ = run_analysis(*inputs)
        self.assertEqual(len(rows), 2)
        self.assert_volume(total, 4, 8, 0)

    def test_pixel_centre_mask(self):
        inputs = self.inputs([self.rectangle(0.2, 0.2, 1.8, 1.2)])
        _, total, _ = run_analysis(*inputs)
        self.assert_volume(total, 2, 4, 0)
        self.assertAlmostEqual(total["footprint_m2"], 1.6, places=7)

    def test_partial_extent(self):
        inputs = self.inputs([self.rectangle(-2, 0, 2, 2)])
        _, total, _ = run_analysis(*inputs)
        self.assert_volume(total, 4, 8, 0)
        self.assertEqual(total["extent_coverage_pct"], 50)
        self.assertEqual(total["coverage_pct"], 100)
        self.assertEqual(total["qc_status"], "PARTIAL COVERAGE")

    def test_nodata_in_both_dems(self):
        heap = np.full((4, 4), 12.0)
        base = np.full((4, 4), 10.0)
        heap[0, 0] = -32767
        base[1, 1] = -32767
        inputs = self.inputs([self.rectangle(0, 0, 4, 4)], heap, base)
        _, total, _ = run_analysis(*inputs)
        self.assert_volume(total, 14, 28, 0)
        self.assertEqual(total["sampled_pixels"], 16)
        self.assertEqual(total["coverage_pct"], 87.5)
        self.assertEqual(total["qc_status"], "PARTIAL COVERAGE")

    def test_no_valid_data(self):
        heap = np.full((4, 4), -32767.0)
        inputs = self.inputs([self.rectangle(0, 0, 4, 4)], heap)
        _, total, _ = run_analysis(*inputs)
        self.assertEqual(total["valid_pixels"], 0)
        self.assertEqual(total["sampled_pixels"], 16)
        self.assertIsNone(total["net_m3"])
        self.assertEqual(total["qc_status"], "NO VALID DATA")

    def test_selected_features_only(self):
        heap, base, polygons = self.inputs(
            [self.rectangle(0, 0, 1, 1), self.rectangle(2, 2, 4, 4)]
        )
        feature = next(polygons.getFeatures())
        polygons.selectByIds([feature.id()])
        rows, total, _ = run_analysis(heap, base, polygons, selected=True)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["heap_id"], str(feature.id()))
        self.assert_volume(total, 1, 2, 0)

    def test_polygon_crs_transformation(self):
        heap = self.raster("heap", np.full((4, 4), 12.0))
        base = self.raster("base", np.full((4, 4), 10.0))
        geom = self.rectangle(0.2, 0.2, 2.8, 2.8)
        transform = QgsCoordinateTransform(
            heap.crs(),
            QgsCoordinateReferenceSystem("EPSG:4326"),
            QgsProject.instance(),
        )
        self.assertEqual(geom.transform(transform), 0)
        polygons = self.vector([geom], epsg=4326)
        _, total, _ = run_analysis(heap, base, polygons)
        self.assert_volume(total, 9, 18, 0)

    def test_signed_difference_raster(self):
        heap_values = np.full((4, 4), 12.0)
        heap_values[1, 1] = 7
        heap_values[1, 2] = 10
        inputs = self.inputs([self.rectangle(1, 1, 3, 3)], heap_values)
        path = self.root / "difference.tif"

        def visualize(ds, crs, window, a, b, valid, geometries, rows):
            _difference(path, ds, window, a, b, valid)

        _, total, _ = run_analysis(*inputs, on_visualize=visualize)
        self.assert_volume(total, 4, 4, 3)
        ds = gdal.Open(str(path))
        self.assertIsNotNone(ds)
        self.assertEqual(ds.GetGeoTransform(), self.gt)
        self.assertEqual((ds.RasterXSize, ds.RasterYSize), (4, 4))
        band = ds.GetRasterBand(1)
        expected = np.full((4, 4), -32767.0)
        expected[1:3, 1:3] = [[-3, 0], [2, 2]]
        np.testing.assert_array_equal(band.ReadAsArray(), expected)
        self.assertEqual(band.GetNoDataValue(), -32767)
        band = None
        ds = None

"""Native GDAL/PyQGIS adapter for the standalone NumPy volume core."""

import math
from time import perf_counter

import numpy as np
from osgeo import gdal, ogr
from qgis.core import QgsCoordinateTransform, QgsGeometry, QgsProject

from .validator import validate
from .volume_core import calculate


def _read(band, x, y, w, h):
    data = band.ReadAsArray(x, y, w, h)
    mask = band.GetMaskBand().ReadAsArray(x, y, w, h)
    if data is None or mask is None:
        raise RuntimeError("Raster read failed.")
    invalid = (mask == 0) | ~np.isfinite(data)
    nd = band.GetNoDataValue()
    if nd is not None and np.isfinite(nd):
        invalid |= data == nd
    return np.ma.array(data, mask=invalid)


def _window(geom, gt, width, height):
    b = geom.boundingBox()
    x0 = max(0, math.floor((b.xMinimum() - gt[0]) / gt[1]))
    x1 = min(width, math.ceil((b.xMaximum() - gt[0]) / gt[1]))
    y0 = max(0, math.floor((b.yMaximum() - gt[3]) / gt[5]))
    y1 = min(height, math.ceil((b.yMinimum() - gt[3]) / gt[5]))
    return x0, y0, max(0, x1 - x0), max(0, y1 - y0)


def _mask(geom, gt, w, h, wkt):
    raster = gdal.GetDriverByName("MEM").Create("", w, h, 1, gdal.GDT_Byte)
    raster.SetGeoTransform(gt)
    raster.SetProjection(wkt)
    raster.GetRasterBand(1).Fill(0)
    vector = ogr.GetDriverByName("Memory").CreateDataSource("mask")
    layer = vector.CreateLayer("footprint", geom_type=ogr.wkbUnknown)
    feature = ogr.Feature(layer.GetLayerDefn())
    shape = ogr.CreateGeometryFromWkb(bytes(geom.asWkb()))
    if shape is None:
        raise ValueError("Cannot convert polygon geometry to OGR.")
    shape.FlattenTo2D()
    feature.SetGeometry(shape)
    if layer.CreateFeature(feature) != 0:
        raise RuntimeError("Cannot create mask feature.")
    if (
        gdal.RasterizeLayer(
            raster, [1], layer, burn_values=[1], options=["ALL_TOUCHED=FALSE"]
        )
        != 0
    ):
        raise RuntimeError("Polygon rasterization failed.")
    return raster.ReadAsArray().astype(bool)


def run_analysis(
    heap,
    base,
    polygons,
    selected=False,
    on_visualize=None,
    on_profile=None,
    on_transect=None,
    on_log=None,
):
    lines = []

    def emit(message):
        lines.append(message)
        if on_log is not None:
            on_log(message)

    emit("STEP 02 — Input inspection and validation")
    checks, ok = validate(heap, base, polygons, selected)
    for line in checks:
        emit(line)
    if not ok:
        raise ValueError("Input validation failed; see preceding messages.")
    emit("STEP 03 — Open source rasters and initialize processing grid")
    hd = gdal.Open(heap.source(), gdal.GA_ReadOnly)
    bd = gdal.Open(base.source(), gdal.GA_ReadOnly)
    if hd is None or bd is None:
        raise RuntimeError("Cannot reopen input rasters.")
    emit("SUCCESS: Both source rasters opened read-only.")
    gt = hd.GetGeoTransform()
    area = abs(gt[1] * gt[5] - gt[2] * gt[4])
    wkt = hd.GetProjection()
    # Reject a layer CRS override: GDAL reads the source grid, not the display CRS.
    from qgis.core import QgsCoordinateReferenceSystem

    for ds, layer in ((hd, heap), (bd, base)):
        crs = QgsCoordinateReferenceSystem.fromWkt(ds.GetProjection())
        if not crs.isValid() or crs != layer.crs():
            raise ValueError("Source raster CRS differs from the QGIS layer CRS.")
    emit(
        f"Source CRS verified; "
        f"grid {hd.RasterXSize} × {hd.RasterYSize}; "
        f"pixel area {area:.12g} m²."
    )
    emit("Raster grids aligned; no resampling performed. Source inputs unchanged.")
    emit("STEP 04 — Vector transformation and individual heap processing")
    emit(f"Vector CRS: {polygons.crs().authid()} → {heap.crs().authid()}")
    tx = QgsCoordinateTransform(polygons.crs(), heap.crs(), QgsProject.instance())
    geometries, rows = [], []

    def measure(geom, label):
        started = perf_counter()
        heap_label = label if label.startswith("TOTAL") else "Heap_" + label
        emit(f"{heap_label}: raster window and mask")
        x, y, w, h = _window(geom, gt, hd.RasterXSize, hd.RasterYSize)
        emit(f"  Window: column {x}, row {y}, width {w}, height {h} pixels.")
        if w and h:
            local_gt = (gt[0] + x * gt[1], gt[1], 0, gt[3] + y * gt[5], 0, gt[5])
            inside = _mask(geom, local_gt, w, h, wkt)
            emit(f"  Pixel-centre mask created: {int(inside.sum()):,} sampled cells.")
            a = _read(hd.GetRasterBand(1), x, y, w, h)
            emit("  Heap DEM window read; NoData and invalid values masked.")
            b = _read(bd.GetRasterBand(1), x, y, w, h)
            emit("  Base DEM window read; NoData and invalid values masked.")
        else:
            inside = np.zeros((0, 0), dtype=bool)
            a = b = np.empty((0, 0))
        emit("  Integrating elevation differences (cut, fill, net) and statistics.")
        result, valid = calculate(a, b, inside, area)
        result["heap_id"] = label
        result["footprint_m2"] = geom.area()
        result["extent_coverage_pct"] = (
            min(
                100.0,
                max(
                    0.0,
                    100
                    * geom.intersection(QgsGeometry.fromRect(heap.extent())).area()
                    / geom.area(),
                ),
            )
            if geom.area() > 0
            else None
        )
        n = result["sampled_pixels"]
        result["coverage_pct"] = 100 * result["valid_pixels"] / n if n else None
        result["qc_status"] = (
            "NO VALID DATA"
            if not result["valid_pixels"]
            else "PARTIAL COVERAGE"
            if result["valid_pixels"] < n
            or not heap.extent().contains(geom.boundingBox())
            else "OK"
        )
        emit(
            f"  Footprint: {result['footprint_m2']:.6f} m²; "
            f"valid area: {result['valid_area_m2']:.6f} m²."
        )
        emit(
            f"  Sampled: {n:,}; "
            f"valid: {result['valid_pixels']:,}; "
            f"excluded invalid: {n - result['valid_pixels']:,}."
        )
        if result["valid_pixels"]:
            pos = round(result["cut_area_m2"] / area)
            neg = round(result["fill_area_m2"] / area)
            emit(
                f"  Positive: {pos:,}; "
                f"negative: {neg:,}; "
                f"zero: {result['valid_pixels'] - pos - neg:,} cells."
            )
            emit(
                f"  Cut: {result['cut_m3']:.8f} m³; "
                f"Fill: {result['fill_m3']:.8f} m³; "
                f"Net: {result['net_m3']:.8f} m³."
            )
            emit(
                "  Elevation difference min/mean/max: "
                f"{result['min_dh_m']:.6f} / "
                f"{result['mean_dh_m']:.6f} / "
                f"{result['max_dh_m']:.6f} m."
            )
        else:
            emit("WARNING: No valid elevation pairs; volumes unavailable.")
        emit(
            f"  QC: {result['qc_status']}; "
            f"extent coverage: {result['extent_coverage_pct']}; "
            f"valid coverage: {result['coverage_pct']} (%)."
        )
        emit(
            "  Footprint area difference: "
            f"{result['valid_area_m2'] - result['footprint_m2']:.6f} m²."
        )
        if label != "TOTAL (union)" and on_transect is not None and valid.any():
            delta = np.where(
                valid, a.data.astype(float) - b.data.astype(float), -np.inf
            )
            rr = int(np.unravel_index(np.argmax(delta), delta.shape)[0])
            cols = np.flatnonzero(valid[rr])
            yy = gt[3] + (y + rr + 0.5) * gt[5]
            on_transect(
                label,
                (
                    gt[0] + (x + cols[0] + 0.5) * gt[1],
                    yy,
                    gt[0] + (x + cols[-1] + 0.5) * gt[1],
                    yy,
                ),
            )
        if label != "TOTAL (union)" and on_profile is not None:
            on_profile(label, a, b, valid, gt[1])
            emit(
                "  Individual elevation profile sampled."
                if valid.any()
                else "  Profile unavailable: no valid pixels."
            )
        emit(f"  Measurement completed in {perf_counter() - started:.3f} s.")
        if label == "TOTAL (union)" and on_visualize is not None:
            emit("STEP 06 — Spatial output generation")
            on_visualize(hd, heap.crs(), (x, y, w, h), a, b, valid, geometries, rows)
        return result

    for f in polygons.selectedFeatures() if selected else polygons.getFeatures():
        geom = QgsGeometry(f.geometry())
        if polygons.crs() != heap.crs() and geom.transform(tx) != 0:
            raise ValueError(f"Feature {f.id()}: transformation failed.")
        if not geom.isGeosValid():
            raise ValueError(f"Feature {f.id()}: invalid transformed geometry.")
        emit(
            f"Heap_{f.id()}: geometry validated"
            + (
                " and transformed in memory."
                if polygons.crs() != heap.crs()
                else "; CRS already matches."
            )
        )
        geometries.append(geom)
        rows.append(measure(geom, str(f.id())))
    emit("STEP 05 — Aggregate calculation and quality control")
    union = QgsGeometry.unaryUnion(geometries)
    if union.isEmpty() or not union.isGeosValid():
        raise ValueError("Cannot construct valid aggregate footprint.")
    total = measure(union, "TOTAL (union)")
    if on_visualize is None:
        emit("STEP 06 — Spatial output generation skipped (disabled).")
    return rows, total, lines

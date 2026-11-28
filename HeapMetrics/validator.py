import math

from osgeo import gdal
from qgis.core import QgsCoordinateTransform, QgsProject, QgsUnitTypes


def validate(heap, base, polygons, selected=False):
    lines, errors, warnings = [], [], []
    if not all(x is not None and x.isValid() for x in (heap, base, polygons)):
        return ["ERROR: Select three valid input layers."], False
    datasets = []
    for label, layer in [("Heap DEM", heap), ("Base DEM", base)]:
        if layer.providerType() != "gdal":
            errors.append(f"{label}: a GDAL-backed raster is required.")
            continue
        try:
            ds = gdal.Open(layer.source(), gdal.GA_ReadOnly)
        except Exception as exc:
            errors.append(f"{label}: {exc}")
            continue
        if ds is None or ds.RasterCount < 1:
            errors.append(f"{label}: cannot open raster band 1.")
            continue
        datasets.append(ds)
        gt = ds.GetGeoTransform()
        band = ds.GetRasterBand(1)
        lines += [
            f"{label}: {layer.name()}",
            f"  CRS: {layer.crs().authid()}",
            f"  Dimensions: {ds.RasterXSize} x {ds.RasterYSize}",
            f"  Pixel size: {gt[1]:.12g}, {gt[5]:.12g}",
            f"  NoData: {band.GetNoDataValue()}",
            f"  Type: {gdal.GetDataTypeName(band.DataType)}",
        ]
        if not layer.crs().isValid():
            errors.append(f"{label}: invalid CRS.")
        if (
            layer.crs().isGeographic()
            or layer.crs().mapUnits() != QgsUnitTypes.DistanceMeters
        ):
            errors.append(f"{label}: projected metre-based CRS required.")
        if gt[2] != 0 or gt[4] != 0 or gt[1] <= 0 or gt[5] >= 0:
            errors.append(f"{label}: north-up, unrotated raster required.")
        if band.GetScale() not in (None, 1) or band.GetOffset() not in (None, 0):
            errors.append(f"{label}: non-default scale/offset not supported yet.")
    if len(datasets) == 2:
        a, b = datasets
        if heap.crs() != base.crs():
            errors.append("Raster CRS mismatch.")
        if (a.RasterXSize, a.RasterYSize) != (b.RasterXSize, b.RasterYSize):
            errors.append("Raster dimensions mismatch.")
        if not all(
            math.isclose(x, y, rel_tol=0, abs_tol=1e-8)
            for x, y in zip(
                a.GetGeoTransform(),
                b.GetGeoTransform(),
                strict=True,
            )
        ):
            errors.append("Raster grid transform mismatch.")
        gt = a.GetGeoTransform()
        lines.append(
            f"Projected pixel area: {abs(gt[1] * gt[5] - gt[2] * gt[4]):.12g} m²"
        )
    lines.append(f"Polygon layer: {polygons.name()} ({polygons.crs().authid()})")
    if not polygons.crs().isValid():
        errors.append("Polygon CRS invalid.")
    features = polygons.selectedFeatures() if selected else polygons.getFeatures()
    count = 0
    try:
        transform = QgsCoordinateTransform(
            polygons.crs(), heap.crs(), QgsProject.instance()
        )
        for feature in features:
            count += 1
            geom = feature.geometry()
            if geom.isNull() or geom.isEmpty() or not geom.isGeosValid():
                errors.append(f"Feature {feature.id()}: empty or invalid geometry.")
                continue
            if polygons.crs() != heap.crs():
                geom.transform(transform)
            if not geom.boundingBox().intersects(heap.extent()):
                errors.append(f"Feature {feature.id()}: outside raster extent.")
            elif not heap.extent().contains(geom.boundingBox()):
                warnings.append(
                    f"Feature {feature.id()}: partially outside raster extent."
                )
    except Exception as exc:
        errors.append(f"Geometry/CRS check failed: {exc}")
    lines.append(f"Features to process: {count}")
    if not count:
        errors.append("No polygon features in current selection.")
    if polygons.crs() != heap.crs():
        lines.append("Polygon coordinate transformation required.")
    warnings.append("Confirm that both DEMs use metres and compatible vertical datums.")
    lines += ["WARNING: " + x for x in warnings] + ["ERROR: " + x for x in errors]
    lines.append(
        "INPUT CHECK FAILED"
        if errors
        else "INPUT CHECK PASSED (metadata and geometry only)"
    )
    return lines, not errors

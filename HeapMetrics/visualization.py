"""Build map layers and a sampled cross-section from the analysis snapshot."""

import tempfile
from datetime import datetime
from pathlib import Path

import numpy as np
from osgeo import gdal
from qgis.core import (
    QgsApplication,
    QgsCategorizedSymbolRenderer,
    QgsColorRampShader,
    QgsFeature,
    QgsField,
    QgsFillSymbol,
    QgsGeometry,
    QgsPalLayerSettings,
    QgsProject,
    QgsRasterLayer,
    QgsRasterShader,
    QgsRendererCategory,
    QgsSingleBandPseudoColorRenderer,
    QgsTextFormat,
    QgsVectorFileWriter,
    QgsVectorLayer,
    QgsVectorLayerSimpleLabeling,
)
from qgis.PyQt.QtCore import QVariant
from qgis.PyQt.QtGui import QColor


def profile_data(a, b, valid, dx):
    """East-west native raster row through the largest valid signed difference."""
    if not valid.any():
        return None
    delta = np.full(valid.shape, -np.inf, dtype=np.float64)
    delta[valid] = a.data[valid].astype(np.float64) - b.data[valid].astype(np.float64)
    row = int(np.unravel_index(np.argmax(delta), delta.shape)[0])
    mask = valid[row]
    heap = np.where(mask, a.data[row], np.nan).astype(np.float64)
    base = np.where(mask, b.data[row], np.nan).astype(np.float64)
    return np.arange(mask.size, dtype=float) * abs(dx), heap, base


def _difference(path, ds, window, a, b, valid):
    x, y, w, h = window
    out = gdal.GetDriverByName("GTiff").Create(
        str(path),
        ds.RasterXSize,
        ds.RasterYSize,
        1,
        gdal.GDT_Float32,
        options=[
            "COMPRESS=DEFLATE",
            "TILED=YES",
            "BLOCKXSIZE=256",
            "BLOCKYSIZE=256",
            "BIGTIFF=IF_SAFER",
        ],
    )
    if out is None:
        raise RuntimeError("Could not create difference raster.")
    out.SetGeoTransform(ds.GetGeoTransform())
    out.SetProjection(ds.GetProjection())
    band = out.GetRasterBand(1)
    values = (
        a.data[valid].astype(np.float64) - b.data[valid].astype(np.float64)
    ).astype(np.float32)
    if not np.isfinite(values).all():
        raise ValueError("Difference exceeds Float32 output range.")
    nodata = float("nan") if np.any(values == -32767.0) else -32767.0
    band.SetNoDataValue(nodata)
    if band.Fill(nodata) != 0:
        raise RuntimeError("Could not initialize difference raster.")
    if w and h:
        arr = np.full((h, w), nodata, dtype=np.float32)
        arr[valid] = values
        if band.WriteArray(arr, x, y) != 0:
            raise RuntimeError("Could not write difference raster.")
    band.FlushCache()
    out.FlushCache()
    band = None
    out = None
    return float(values.min()), float(values.max())


def _ramp_stops(lo, hi):
    """Return only real-range stops; zero is neutral when present."""
    if lo == hi:
        return [(lo, "#B2182B" if lo > 0 else "#2166AC" if lo < 0 else "#D9D9D9")]
    if lo >= 0:
        return [(lo, "#F7F7F7" if lo == 0 else "#F4A582"), (hi, "#B2182B")]
    if hi <= 0:
        return [(lo, "#2166AC"), (hi, "#F7F7F7" if hi == 0 else "#92C5DE")]
    return [(lo, "#2166AC"), (0.0, "#F7F7F7"), (hi, "#B2182B")]


def _raster_style(layer, lo, hi):
    shader = QgsColorRampShader(lo, hi)
    shader.setColorRampType(
        QgsColorRampShader.Exact if lo == hi else QgsColorRampShader.Interpolated
    )
    item = QgsColorRampShader.ColorRampItem
    stops = _ramp_stops(lo, hi)
    shader.setColorRampItemList(
        [item(value, QColor(color), f"{value:.8g} m") for value, color in stops]
    )
    raster_shader = QgsRasterShader(lo, hi)
    raster_shader.setRasterShaderFunction(shader)
    renderer = QgsSingleBandPseudoColorRenderer(layer.dataProvider(), 1, raster_shader)
    renderer.setClassificationMin(lo)
    renderer.setClassificationMax(hi)
    layer.setRenderer(renderer)
    layer.triggerRepaint()


def _polygon_layer(crs, geometries, rows, path):
    layer = QgsVectorLayer("MultiPolygon", "Heap volumes", "memory")
    layer.setCrs(crs)
    provider = layer.dataProvider()
    fields = [
        ("heap_id", QVariant.String),
        ("cut_m3", QVariant.Double),
        ("fill_m3", QVariant.Double),
        ("net_m3", QVariant.Double),
        ("footprint_m2", QVariant.Double),
        ("valid_area_m2", QVariant.Double),
        ("valid_pixels", QVariant.LongLong),
        ("max_dh_m", QVariant.Double),
        ("coverage_pct", QVariant.Double),
        ("qc_status", QVariant.String),
    ]
    if not provider.addAttributes([QgsField(k, t) for k, t in fields]):
        raise RuntimeError("Could not create result attributes.")
    layer.updateFields()
    features = []
    for geom, row in zip(geometries, rows, strict=True):
        geom = QgsGeometry(geom)
        geom.get().dropZValue()
        geom.get().dropMValue()
        geom.convertToMultiType()
        feature = QgsFeature(layer.fields())
        feature.setGeometry(geom)
        feature.setAttributes([row.get(k) for k, _ in fields])
        features.append(feature)
    if not provider.addFeatures(features)[0]:
        raise RuntimeError("Could not create result geometries.")
    layer.updateExtents()
    opts = QgsVectorFileWriter.SaveVectorOptions()
    opts.driverName = "GPKG"
    opts.layerName = "heap_volumes"
    result = QgsVectorFileWriter.writeAsVectorFormatV3(
        layer, str(path), QgsProject.instance().transformContext(), opts
    )
    if result[0] != QgsVectorFileWriter.NoError:
        raise RuntimeError(f"Could not save visualization polygons: {result[1]}")
    result_layer = QgsVectorLayer(
        str(path) + "|layername=heap_volumes", "Heap volumes", "ogr"
    )
    if not result_layer.isValid():
        raise RuntimeError("Could not load visualization polygons.")
    return result_layer


def _polygon_style(layer, rows):
    # Volume-ranked outlines with transparent interiors
    # keep the difference raster visible.
    values = sorted({r["net_m3"] for r in rows if r["net_m3"] is not None})
    palette = ["#69A8D4", "#3587BA", "#00568F", "#00375C"]
    categories = []
    for row in rows:
        value = row["net_m3"]
        rank = values.index(value) if value is not None else 0
        index = round(3 * rank / max(1, len(values) - 1)) if len(values) > 1 else 2
        color = palette[index] if value is not None else "#808080"
        symbol = QgsFillSymbol.createSimple(
            {
                "style": "no",
                "outline_style": "solid",
                "outline_color": color,
                "outline_width": "0.8",
            }
        )
        label = (
            f"Heap {row['heap_id']} — {value:,.2f} m³"
            if value is not None
            else f"Heap {row['heap_id']} — N/A"
        )
        categories.append(QgsRendererCategory(str(row["heap_id"]), symbol, label))
    layer.setRenderer(QgsCategorizedSymbolRenderer("heap_id", categories))
    update_labels(layer)


def update_labels(layer, unit="m³"):
    from .units import VOLUME

    factor = VOLUME[unit]
    settings = QgsPalLayerSettings()
    settings.isExpression = True
    parts = ["'Heap_' || \"heap_id\""]
    for label, key in [("Cut", "cut_m3"), ("Fill", "fill_m3"), ("Net", "net_m3")]:
        parts.append(
            f"'{label}: ' || "
            f'coalesce(format_number("{key}" * {factor:.17g}, 2) '
            f"|| ' {unit}', 'N/A')"
        )
    settings.fieldName = " || '\\n' || ".join("(" + part + ")" for part in parts)
    fmt = QgsTextFormat()
    fmt.setSize(10)
    fmt.setColor(QColor("#00568F"))
    from qgis.core import QgsTextBufferSettings

    buffer = QgsTextBufferSettings()
    buffer.setEnabled(True)
    buffer.setSize(1)
    buffer.setColor(QColor("white"))
    fmt.setBuffer(buffer)
    settings.setFormat(fmt)
    layer.setLabeling(QgsVectorLayerSimpleLabeling(settings))
    layer.setLabelsEnabled(True)
    layer.triggerRepaint()


def create_layers(ds, crs, window, a, b, valid, geometries, rows, on_log=None):
    """Generate durable visualization files; never overwrite previous runs."""
    emit = on_log or (lambda message: None)
    if not valid.any():
        raise ValueError("No valid pixels for spatial visualization.")
    root = Path(QgsApplication.qgisSettingsDirPath()) / "HeapMetrics" / "visualizations"
    root.mkdir(parents=True, exist_ok=True)
    folder = Path(tempfile.mkdtemp(prefix="run_", dir=str(root)))
    path = folder / "difference.tif"
    emit("Writing masked, compressed Difference DEM on original grid.")
    lo, hi = _difference(path, ds, window, a, b, valid)
    emit(f"SUCCESS: Saved {path}; actual range {lo:.8g} to {hi:.8g} m.")
    raster = QgsRasterLayer(str(path), "Elevation difference (m)", "gdal")
    if not raster.isValid():
        raise RuntimeError("Could not load difference raster.")
    _raster_style(raster, lo, hi)
    emit("Adaptive raster colour ramp applied.")
    polygons = _polygon_layer(crs, geometries, rows, folder / "heap_volumes.gpkg")
    _polygon_style(polygons, rows)
    emit(
        f"SUCCESS: Heap volume GeoPackage written; "
        f"{len(rows)} result features styled and labelled."
    )
    project = QgsProject.instance()
    group = project.layerTreeRoot().insertGroup(
        0, "HeapMetrics — " + datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    )
    project.addMapLayer(raster, False)
    group.addLayer(raster)
    project.addMapLayer(polygons, False)
    group.insertLayer(0, polygons)
    emit("SUCCESS: Result raster and polygon layers added to QGIS.")
    return str(folder), None, polygons.id()

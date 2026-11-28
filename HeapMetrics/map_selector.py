"""Map selection for disk-backed and newly digitized memory polygon layers."""

from qgis.core import (
    QgsFeatureRequest,
    QgsGeometry,
    QgsPointXY,
    QgsProject,
    QgsRectangle,
    QgsWkbTypes,
)
from qgis.gui import QgsMapTool, QgsRubberBand
from qgis.PyQt.QtCore import Qt, pyqtSignal
from qgis.PyQt.QtGui import QColor


class HeapMapTool(QgsMapTool):
    finished = pyqtSignal()
    feedback = pyqtSignal(str)

    def __init__(self, canvas, layer_id):
        super().__init__(canvas)
        self.layer_id = layer_id
        self.setCursor(Qt.CrossCursor)
        # Canvas overlay remains visible even when result rasters obscure the input.
        self.band = QgsRubberBand(canvas, QgsWkbTypes.PolygonGeometry)
        self.band.setColor(QColor(255, 190, 0, 100))
        self.band.setStrokeColor(QColor("#E6A000"))
        self.band.setWidth(3)
        self._highlight()

    def _layer(self):
        return QgsProject.instance().mapLayer(self.layer_id)

    def _highlight(self):
        self.band.reset(QgsWkbTypes.PolygonGeometry)
        layer = self._layer()
        if layer is not None:
            for feature in layer.selectedFeatures():
                if feature.hasGeometry():
                    self.band.addGeometry(feature.geometry(), layer)
        self.band.show()

    def canvasReleaseEvent(self, event):
        if event.button() == Qt.RightButton:
            self.finished.emit()
            return
        if event.button() != Qt.LeftButton:
            return
        try:
            layer = self._layer()
            if layer is None or not layer.isValid():
                self.feedback.emit("Heap layer no longer available.")
                self.finished.emit()
                return
            # Use the map tool's canvas-to-layer transform,
            # including project CRS context.
            point = QgsPointXY(self.toLayerCoordinates(layer, event.pos()))
            shape = QgsGeometry.fromPointXY(point)
            eps = max(abs(point.x()), abs(point.y()), 1.0) * 1e-12
            rect = QgsRectangle(
                point.x() - eps, point.y() - eps, point.x() + eps, point.y() + eps
            )

            # Newly digitized memory layers may have stale provider extent/index state.
            # Scan their features directly; never rely on a provider
            # spatial filter alone.
            def exact_hits(features):
                return {
                    f.id()
                    for f in features
                    if f.hasGeometry() and f.geometry().intersects(shape)
                }

            if layer.providerType() == "memory":
                hits = exact_hits(layer.getFeatures())
            else:
                hits = exact_hits(
                    layer.getFeatures(QgsFeatureRequest().setFilterRect(rect))
                )
                if not hits:
                    hits = exact_hits(layer.getFeatures())
            if not hits:
                self.feedback.emit(
                    f"No heap at this point in {layer.name()}. "
                    "Click inside a heap or right-click to finish."
                )
                return
            ids = set(layer.selectedFeatureIds())
            layer.selectByIds(list(ids.symmetric_difference(hits)))
            self._highlight()
            layer.triggerRepaint()
            self.canvas().refresh()
            self.feedback.emit(
                f"{layer.selectedFeatureCount()} heap feature(s) "
                f"selected in {layer.name()}. "
                "Right-click or Esc to return."
            )
        except Exception as exc:
            self.feedback.emit(f"Map selection failed: {exc}")

    def keyPressEvent(self, event):
        if event.key() == Qt.Key_Escape:
            self.finished.emit()
        else:
            super().keyPressEvent(event)

    def cleanup(self):
        self.band.reset(QgsWkbTypes.PolygonGeometry)
        self.canvas().scene().removeItem(self.band)

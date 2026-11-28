from qgis.core import QgsGeometry, QgsPointXY, QgsWkbTypes
from qgis.gui import QgsMapTool, QgsRubberBand
from qgis.PyQt.QtCore import Qt, pyqtSignal
from qgis.PyQt.QtGui import QColor


class DrawTool(QgsMapTool):
    finished = pyqtSignal()
    feedback = pyqtSignal(str)
    polygon = pyqtSignal(object)

    def __init__(self, canvas):
        super().__init__(canvas)
        self.points = []
        self.band = QgsRubberBand(canvas, QgsWkbTypes.PolygonGeometry)
        self.band.setColor(QColor(0, 86, 143, 100))
        self.band.setWidth(2)
        self.setCursor(Qt.CrossCursor)

    def redraw(self, extra=None):
        self.band.reset(QgsWkbTypes.PolygonGeometry)
        for p in self.points + ([extra] if extra is not None else []):
            self.band.addPoint(p)

    def canvasMoveEvent(self, event):
        if self.points:
            self.redraw(QgsPointXY(self.toMapCoordinates(event.pos())))

    def canvasReleaseEvent(self, event):
        if event.button() == Qt.LeftButton:
            self.points.append(QgsPointXY(self.toMapCoordinates(event.pos())))
            self.redraw()
        elif event.button() == Qt.RightButton:
            if len({(p.x(), p.y()) for p in self.points}) < 3:
                self.feedback.emit("Add at least three distinct vertices.")
                return
            g = QgsGeometry.fromPolygonXY([self.points + [self.points[0]]])
            if g.isEmpty() or not g.isGeosValid() or g.area() <= 0:
                self.feedback.emit("Invalid polygon. Undo vertices or cancel.")
                return
            self.polygon.emit(g)
            self.finished.emit()

    def keyPressEvent(self, event):
        if event.key() == Qt.Key_Escape:
            self.finished.emit()
        elif event.key() == Qt.Key_Backspace and self.points:
            self.points.pop()
            self.redraw()

    def cleanup(self):
        self.band.reset(QgsWkbTypes.PolygonGeometry)
        self.canvas().scene().removeItem(self.band)

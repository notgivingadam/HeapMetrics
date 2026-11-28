"""Dependency-free Qt elevation profile display."""

import numpy as np
from qgis.PyQt.QtCore import QRectF, Qt
from qgis.PyQt.QtGui import QColor, QPainter, QPainterPath, QPen
from qgis.PyQt.QtWidgets import QWidget


class ProfileWidget(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.data = None
        self.unit = "m"
        self.setMinimumHeight(220)

    def set_data(self, data):
        if data is not None:
            x, heap, base = (np.asarray(values) for values in data)
            if x.ndim != 1 or x.shape != heap.shape or x.shape != base.shape:
                raise ValueError("Profile arrays must be one-dimensional and match.")
            data = (x, heap, base)
        self.data = data
        self.update()

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.fillRect(self.rect(), QColor("white"))
        if self.data is None:
            p.setPen(QColor("#00568F"))
            p.drawText(
                self.rect(),
                Qt.AlignCenter,
                "Select an individual heap to display its elevation profile.",
            )
            return
        from .units import LENGTH

        x, a, b = self.data
        factor = LENGTH[self.unit]
        x, a, b = x * factor, a * factor, b * factor
        valid = np.isfinite(a) & np.isfinite(b)
        if not valid.any():
            return
        lo = float(min(a[valid].min(), b[valid].min()))
        hi = float(max(a[valid].max(), b[valid].max()))
        pad = max((hi - lo) * 0.08, 0.1)
        lo -= pad
        hi += pad
        left, top, right, bottom = 65, 25, self.width() - 25, self.height() - 48
        if right <= left or bottom <= top:
            return
        width = right - left
        height = bottom - top
        xmax = max(float(x[-1]), 1e-9)

        def px(v):
            return left + width * v / xmax

        def py(v):
            return bottom - height * (v - lo) / (hi - lo)

        for i in range(5):
            v = lo + (hi - lo) * i / 4
            yy = py(v)
            p.setPen(QPen(QColor("#DCE6ED"), 1))
            p.drawLine(int(left), int(yy), int(right), int(yy))
            p.setPen(QColor("#263746"))
            p.drawText(
                QRectF(0, yy - 10, left - 7, 20),
                Qt.AlignRight | Qt.AlignVCenter,
                f"{v:.2f}",
            )
            xx = xmax * i / 4
            p.drawText(
                QRectF(px(xx) - 30, bottom + 4, 60, 20), Qt.AlignCenter, f"{xx:.1f}"
            )
        p.setPen(QColor("#263746"))
        p.drawText(
            QRectF(left, bottom + 25, width, 20),
            Qt.AlignCenter,
            "Distance east along raster row (" + self.unit + ")",
        )
        p.save()
        p.translate(12, (top + bottom) / 2)
        p.rotate(-90)
        p.drawText(
            QRectF(-80, -9, 160, 18), Qt.AlignCenter, "Elevation (" + self.unit + ")"
        )
        p.restore()
        for data, color in [(a, "#00568F"), (b, "#D97706")]:
            path = QPainterPath()
            active = False
            for xx, yy in zip(x, data, strict=True):
                if not np.isfinite(yy):
                    active = False
                    continue
                if active:
                    path.lineTo(px(xx), py(yy))
                else:
                    path.moveTo(px(xx), py(yy))
                    active = True
            p.setPen(QPen(QColor(color), 2))
            p.drawPath(path)

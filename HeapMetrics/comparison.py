from qgis.PyQt.QtCore import QRectF, Qt
from qgis.PyQt.QtGui import QColor, QPainter
from qgis.PyQt.QtWidgets import QWidget

from .units import VOLUME

SERIES = [
    ("Cut", "cut_m3", "#00568F"),
    ("Fill", "fill_m3", "#D97706"),
    ("Net", "net_m3", "#70A8CF"),
]


class ComparisonWidget(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.unit = "m³"
        self.set_rows([])

    def set_rows(self, rows):
        self.rows = list(rows)
        self.setMinimumSize(max(360, 90 + len(self.rows) * 180), 310)
        self.update()

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.fillRect(self.rect(), QColor("white"))
        if not self.rows:
            p.drawText(
                self.rect(), Qt.AlignCenter, "Calculate volumes to compare heaps."
            )
            return
        factor = VOLUME[self.unit]
        vals = [
            r[k] * factor for r in self.rows for _, k, _ in SERIES if r[k] is not None
        ]
        lo = min([0] + vals)
        hi = max([0] + vals)
        span = hi - lo or 1
        hi += span * 0.18
        lo -= span * 0.12
        left, right, top, bottom = 85, self.width() - 18, 32, self.height() - 65

        def y(v):
            return bottom - (v - lo) / (hi - lo) * (bottom - top)

        for i in range(5):
            v = lo + (hi - lo) * i / 4
            yy = y(v)
            p.setPen(QColor("#DCE6ED"))
            p.drawLine(int(left), int(yy), int(right), int(yy))
            p.setPen(QColor("#263746"))
            p.drawText(
                QRectF(0, yy - 9, left - 5, 18),
                Qt.AlignRight | Qt.AlignVCenter,
                f"{v:,.0f}",
            )
        p.setPen(QColor("#263746"))
        p.drawLine(int(left), int(y(0)), int(right), int(y(0)))
        step = (right - left) / len(self.rows)
        bw = min(35, step / 4)
        for i, r in enumerate(self.rows):
            cx = left + (i + 0.5) * step
            for j, (_, k, c) in enumerate(SERIES):
                val = r[k]
                xx = cx + (j - 1) * bw * 1.25
                if val is None:
                    label = "N/A"
                    yy = y(0)
                else:
                    val *= factor
                    yy = y(val)
                    p.fillRect(
                        QRectF(xx - bw / 2, min(yy, y(0)), bw, max(1, abs(yy - y(0)))),
                        QColor(c),
                    )
                    label = f"{val:,.2f}"
                p.setPen(QColor("#263746"))
                p.drawText(
                    QRectF(
                        xx - step / 6,
                        yy - 20 if val is None or val >= 0 else yy + 1,
                        step / 3,
                        19,
                    ),
                    Qt.AlignCenter,
                    label,
                )
            p.drawText(
                QRectF(cx - step / 2, bottom + 3, step, 20),
                Qt.AlignCenter,
                "Heap_" + str(r["heap_id"]),
            )
        p.drawText(
            QRectF(left, 0, right - left, 24),
            Qt.AlignCenter,
            "Volume (" + self.unit + ")",
        )
        for j, (label, _, c) in enumerate(SERIES):
            xx = self.width() / 2 - 135 + j * 90
            p.fillRect(QRectF(xx, self.height() - 24, 15, 12), QColor(c))
            p.setPen(QColor("#263746"))
            p.drawText(
                QRectF(xx + 19, self.height() - 28, 65, 20), Qt.AlignVCenter, label
            )

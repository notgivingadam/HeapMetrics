from contextlib import suppress
from datetime import datetime
from pathlib import Path
from time import perf_counter

from qgis.core import (
    QgsCoordinateTransform,
    QgsFeature,
    QgsField,
    QgsGeometry,
    QgsMapLayerProxyModel,
    QgsMapRendererParallelJob,
    QgsMapSettings,
    QgsPointXY,
    QgsProject,
    QgsRasterLayer,
    QgsRectangle,
    QgsVectorFileWriter,
    QgsVectorLayer,
    QgsWkbTypes,
)
from qgis.gui import QgsMapLayerComboBox
from qgis.PyQt.QtCore import QSettings, QSize, Qt, QVariant
from qgis.PyQt.QtGui import (
    QColor,
    QFont,
    QFontMetrics,
    QIcon,
    QPainter,
    QPalette,
    QPen,
    QPixmap,
)
from qgis.PyQt.QtWidgets import (
    QAbstractItemView,
    QApplication,
    QCheckBox,
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QFileDialog,
    QFormLayout,
    QFrame,
    QGroupBox,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QMessageBox,
    QProgressBar,
    QPushButton,
    QScrollArea,
    QSizePolicy,
    QTabBar,
    QTableWidget,
    QTableWidgetItem,
    QTabWidget,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)

from .comparison import ComparisonWidget
from .dashboard import area_statistics, number, quality_summary
from .draw_tool import DrawTool
from .export_manager import export_snapshot
from .logger import ProcessingLog, log_html
from .map_selector import HeapMapTool
from .processor import run_analysis
from .profile import ProfileWidget
from .theme import font_family, stylesheet
from .units import AREA, DEFAULT, LENGTH, VOLUME, convert
from .validator import validate
from .visualization import create_layers, profile_data, update_labels


class NumericItem(QTableWidgetItem):
    def __lt__(self, other):
        a, b = self.data(Qt.UserRole), other.data(Qt.UserRole)
        if a is None:
            return b is not None
        if b is None:
            return False
        return a < b


class ReadableTabBar(QTabBar):
    """Reserve room for bold text, including on high-DPI displays."""

    def tabSizeHint(self, index):
        size = super().tabSizeHint(index)
        font = QFont(self.font())
        font.setBold(True)
        width = QFontMetrics(font).horizontalAdvance(self.tabText(index)) + 44
        return QSize(max(size.width(), width, 124), max(size.height(), 44))

    def wheelEvent(self, event):
        # Leave the wheel to the enclosing scroll area, not tab navigation.
        event.ignore()

    def minimumTabSizeHint(self, index):
        return self.tabSizeHint(index)


class ReadableTabs(QTabWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setTabBar(ReadableTabBar(self))
        self.setDocumentMode(False)
        self.tabBar().setDrawBase(False)


class HeapDialog(QDialog):
    def __init__(self, iface, parent=None):
        super().__init__(parent)
        self.iface = iface
        self.units = DEFAULT
        self.manual_id = None
        self.transects = {}
        self.result_layer_id = None
        self.transect_id = None
        self.card_units = {}
        self.stat_names = {}
        self.indicators = {}
        self._map_tool = None
        self._previous_tool = None
        self.setWindowTitle("HeapMetrics v1.0.0")
        logo_path = str(Path(__file__).with_name("icon.png"))
        self.setWindowIcon(QIcon(logo_path))
        self.setStyleSheet(stylesheet(font_family()))
        self.setWindowFlags(
            Qt.Window
            | Qt.WindowTitleHint
            | Qt.WindowSystemMenuHint
            | Qt.WindowMinMaxButtonsHint
            | Qt.WindowCloseButtonHint
        )
        self.setSizeGripEnabled(True)
        self.setMinimumSize(520, 360)
        self.resize(1240, 820)
        self._selection_layer = None
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        viewport = QScrollArea(self)
        viewport.setFrameShape(QFrame.NoFrame)
        viewport.setWidgetResizable(True)
        viewport.setSizeAdjustPolicy(QScrollArea.AdjustIgnored)
        viewport.setMinimumSize(0, 0)
        viewport.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Ignored)
        content = QWidget()
        layout = QVBoxLayout(content)
        viewport.setWidget(content)
        outer.addWidget(viewport, 1)
        layout.setContentsMargins(14, 14, 14, 10)
        layout.setSpacing(9)
        header = QFrame()
        header.setObjectName("brandHeader")
        hl = QHBoxLayout(header)
        hl.setContentsMargins(12, 8, 14, 8)
        logo = QLabel()
        logo.setObjectName("brandLogo")
        logo.setAlignment(Qt.AlignCenter)
        logo.setPixmap(
            QPixmap(logo_path).scaled(
                145, 100, Qt.KeepAspectRatio, Qt.SmoothTransformation
            )
        )
        logo.setFixedSize(155, 105)
        hl.addWidget(logo)
        brand = QVBoxLayout()
        brand.setSpacing(2)
        title = QLabel("Heap<i>Metrics</i>")
        title.setObjectName("brandTitle")
        brand.addWidget(title)
        subtitle = QLabel("Cut, Fill and Net Volume Analyzer")
        subtitle.setObjectName("brandSubtitle")
        brand.addWidget(subtitle)
        hl.addLayout(brand, 1)
        ver = QLabel("v1.0.0")
        ver.setObjectName("versionBadge")
        hl.addWidget(ver, 0, Qt.AlignTop)
        layout.addWidget(header)
        group = QGroupBox("Input datasets")
        form = QFormLayout(group)
        self.heap = QgsMapLayerComboBox()
        self.base = QgsMapLayerComboBox()
        self.polygons = QgsMapLayerComboBox()
        for combo in (self.heap, self.base):
            combo.setFilters(QgsMapLayerProxyModel.RasterLayer)
            combo.setAllowEmptyLayer(True)
            combo.setLayer(None)
        self.polygons.setFilters(QgsMapLayerProxyModel.PolygonLayer)
        self.polygons.setAllowEmptyLayer(True)
        self.polygons.setLayer(None)
        for label, combo, polygon in [
            ("Heap DEM", self.heap, False),
            ("Base DEM", self.base, False),
            ("Heap polygons", self.polygons, True),
        ]:
            line = QHBoxLayout()
            line.addWidget(combo, 1)
            browse = QPushButton("Browse")
            browse.setToolTip("Open a local file and load it into QGIS")
            browse.clicked.connect(
                lambda checked=False, c=combo, p=polygon: self.browse_input(c, p)
            )
            line.addWidget(browse)
            form.addRow(label, line)
        self.mode = QComboBox()
        self.mode.addItems(["All heap features", "Selected heap features only"])
        self.map_button = QPushButton("Select Heaps On Map")
        self.map_button.clicked.connect(self.start_map_selection)
        self.selection_label = QLabel("0 selected")
        self.clear_selection_button = QPushButton("Clear Selection")
        self.clear_selection_button.clicked.connect(self.clear_selection)
        self.clear_selection_button.setToolTip("Clear heap selection")
        selection_row = QHBoxLayout()
        selection_row.setContentsMargins(0, 0, 0, 0)
        selection_row.setSpacing(6)
        selection_row.addWidget(self.mode, 1)
        selection_row.addWidget(self.map_button)
        selection_row.addWidget(self.selection_label)
        selection_row.addWidget(self.clear_selection_button)
        form.addRow("Selection", selection_row)
        draw = QPushButton("Draw Heap Boundary")
        draw.clicked.connect(self.start_draw)
        save = QPushButton("Save Drawn Heaps")
        save.clicked.connect(self.save_drawn)
        drawing_row = QHBoxLayout()
        drawing_row.setContentsMargins(0, 0, 0, 0)
        drawing_row.setSpacing(6)
        drawing_row.addWidget(draw)
        drawing_row.addWidget(save)
        drawing_row.addStretch(1)
        for control in (self.map_button, self.clear_selection_button, draw, save):
            control.setObjectName("compactInputButton")
            control.setSizePolicy(QSizePolicy.Maximum, QSizePolicy.Fixed)
        form.addRow("Drawing", drawing_row)
        self.visualize = QCheckBox("Generate And Load Spatial Visualization")
        self.visualize.setChecked(True)
        form.addRow(self.visualize)
        layout.addWidget(group)
        buttons = QHBoxLayout()
        check = QPushButton("Validate Inputs")
        check.clicked.connect(self.check)
        buttons.addWidget(check)
        self.run_button = QPushButton("Calculate Volumes")
        self.run_button.clicked.connect(self.calculate)
        buttons.addWidget(self.run_button)
        units = QPushButton("Units")
        units.clicked.connect(self.choose_units)
        buttons.addWidget(units)
        close = QPushButton("Close")
        close.clicked.connect(self.close)
        buttons.addWidget(close)
        layout.addLayout(buttons)
        self.status = QLabel("Not validated")
        layout.addWidget(self.status)
        self.elapsed = QLabel("Processing time: —")
        layout.addWidget(self.elapsed)
        self.tabs = ReadableTabs()
        layout.addWidget(self.tabs, 1)
        tab_bar = self.tabs.tabBar()
        tab_bar.setElideMode(Qt.ElideNone)
        tab_bar.setUsesScrollButtons(True)
        tab_bar.setExpanding(False)
        overview = QWidget()
        ov = QVBoxLayout(overview)
        cards = QHBoxLayout()
        self.cards = {}
        for key, title in [
            ("cut_m3", "Cut Volume"),
            ("fill_m3", "Fill Volume"),
            ("net_m3", "Net Volume"),
        ]:
            card = QFrame()
            card.setObjectName("volumeCard")
            cl = QVBoxLayout(card)
            cl.setContentsMargins(10, 10, 10, 10)
            cl.setSpacing(3)
            heading = QLabel(title)
            heading.setObjectName("volumeTitle")
            heading.setAlignment(Qt.AlignCenter)
            cl.addWidget(heading)
            val = QLabel("—")
            val.setObjectName("volumeValue")
            val.setAlignment(Qt.AlignCenter)
            cl.addWidget(val)
            unit = QLabel("m³")
            unit.setObjectName("volumeUnit")
            unit.setAlignment(Qt.AlignCenter)
            cl.addWidget(unit)
            cards.addWidget(card, 1)
            self.cards[key] = val
            self.card_units[key] = unit
        ov.addLayout(cards)
        stats = QGroupBox("Aggregate statistics")
        sf = QFormLayout(stats)
        self.stats = {}
        qc_page = QWidget()
        ql = QVBoxLayout(qc_page)
        qg = QGroupBox("Technical statistics")
        qf = QFormLayout(qg)
        ql.addWidget(qg)
        technical = {
            "valid_area_m2",
            "valid_pixels",
            "area_delta_m2",
            "area_delta_pct",
            "extent_coverage_pct",
            "cut_area_m2",
            "fill_area_m2",
            "zero_area_m2",
        }
        for key, label in [
            ("heaps", "Heaps processed"),
            ("footprint_m2", "Footprint area (m²)"),
            ("valid_area_m2", "Valid raster area (m²)"),
            ("valid_pixels", "Valid pixels"),
            ("mean_dh_m", "Mean elevation difference (m)"),
            ("cut_area_m2", "Area above base (m²)"),
            ("fill_area_m2", "Area below base (m²)"),
            ("zero_area_m2", "Area equal to base (m²)"),
            ("area_delta_m2", "Footprint Area Difference (m²)"),
            ("area_delta_pct", "Relative Area Difference (%)"),
            ("extent_coverage_pct", "Raster extent coverage (%)"),
        ]:
            v = QLabel("—")
            v.setAlignment(Qt.AlignCenter)
            name = QLabel(label)
            name.setAlignment(Qt.AlignCenter)
            self.stats[key] = v
            self.stat_names[key] = (name, label)
            if key in technical:
                qf.addRow(name, v)
            else:
                mini = QLabel()
                mini.setFixedSize(84, 52)
                mini.setAlignment(Qt.AlignCenter)
                self.indicators[key] = mini
                mini.setPixmap(self.stat_icon(key))
                row = QHBoxLayout()
                row.setSpacing(16)
                row.addWidget(mini)
                row.addWidget(v, 1)
                sf.addRow(name, row)
        ov.addWidget(stats)
        self.coverage = QProgressBar()
        self.coverage.setRange(0, 10000)
        palette = self.coverage.palette()
        palette.setColor(QPalette.Text, QColor("white"))
        palette.setColor(QPalette.WindowText, QColor("white"))
        palette.setColor(QPalette.HighlightedText, QColor("white"))
        self.coverage.setPalette(palette)
        self.coverage.setFormat("Not calculated")
        ql.addWidget(QLabel("Valid elevation coverage within raster extent"))
        ql.addWidget(self.coverage)
        ql.addStretch()
        self.qc = QLabel("No results yet")
        self.qc.setWordWrap(True)
        ov.addWidget(self.qc)
        ov.addStretch()
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.NoFrame)
        scroll.setWidget(overview)
        self.tabs.addTab(scroll, "Overview")
        detail = QWidget()
        dl = QVBoxLayout(detail)
        self.fields = [
            ("heap_id", "Heap FID"),
            ("footprint_m2", "Footprint m²"),
            ("cut_m3", "Cut m³"),
            ("fill_m3", "Fill m³"),
            ("net_m3", "Net m³"),
            ("mean_dh_m", "Mean Δh m"),
            ("min_dh_m", "Min Δh m"),
            ("max_dh_m", "Max Δh m"),
        ]
        self.results = QTableWidget(0, len(self.fields))
        self.results.setHorizontalHeaderLabels([label for _, label in self.fields])
        self.results.horizontalHeader().setDefaultAlignment(Qt.AlignCenter)
        self.results.verticalHeader().setDefaultAlignment(Qt.AlignCenter)
        self.results.setEditTriggers(QTableWidget.NoEditTriggers)
        self.results.horizontalHeader().setSectionResizeMode(
            QHeaderView.ResizeToContents
        )
        self.results.setSortingEnabled(True)
        self.results.setAlternatingRowColors(True)
        dl.addWidget(self.results)
        self.total_label = QLabel("Aggregate total: —")
        self.total_label.setWordWrap(True)
        self.total_label.setStyleSheet("font-weight:bold;color:#00568F;")
        dl.addWidget(self.total_label)
        self.results.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.results.setSelectionMode(QAbstractItemView.SingleSelection)
        zoom = QPushButton("Zoom To Selected Heap")
        zoom.clicked.connect(self.zoom_selected)
        dl.addWidget(zoom)
        self.results.cellDoubleClicked.connect(lambda *_: self.zoom_selected())
        self.tabs.addTab(detail, "Heap Details")
        spatial = QWidget()
        sl = QVBoxLayout(spatial)
        self.spatial_info = QLabel(
            "Enable spatial visualization and calculate volumes to create map layers."
        )
        self.spatial_info.setWordWrap(True)
        self.spatial_info.setTextInteractionFlags(Qt.TextSelectableByMouse)
        sl.addWidget(self.spatial_info)
        self.profile_note = QLabel(
            "West-to-east elevation profile through the "
            "point of maximum elevation difference."
        )
        self.profile_note.setWordWrap(True)
        sl.addWidget(self.profile_note)
        self.profile_note.setToolTip(
            "Largest signed heap minus base elevation. "
            "Gaps indicate excluded or invalid pixels."
        )
        self.transect_button = QPushButton("Show Transect On Map")
        self.transect_button.setEnabled(False)
        self.transect_button.clicked.connect(self.show_transect)
        sl.addWidget(self.transect_button)
        self.profiles = {}
        self.profile_choice = QComboBox()
        self.profile_choice.addItem("Select A Heap", None)
        sl.addWidget(self.profile_choice)
        self.profile_choice.currentIndexChanged.connect(self.change_profile)
        self.profile = ProfileWidget()
        sl.addWidget(self.profile, 1)
        legend_box = QFrame()
        legend_box.setObjectName("profileLegend")
        ll = QHBoxLayout(legend_box)
        ll.setContentsMargins(10, 6, 10, 6)
        ll.setSpacing(18)
        ll.addStretch()
        h_line = QFrame()
        h_line.setFrameShape(QFrame.HLine)
        h_line.setFixedWidth(32)
        h_line.setStyleSheet(
            "color:#00568F; background:#00568F; border:0; "
            "min-height:3px; max-height:3px;"
        )
        h_label = QLabel("Heap DEM")
        h_label.setStyleSheet("color:#00568F; font-weight:600;")
        ll.addWidget(h_line)
        ll.addWidget(h_label)
        b_line = QFrame()
        b_line.setFrameShape(QFrame.HLine)
        b_line.setFixedWidth(32)
        b_line.setStyleSheet(
            "color:#D97706; background:#D97706; border:0; "
            "min-height:3px; max-height:3px;"
        )
        b_label = QLabel("Base DEM")
        b_label.setStyleSheet("color:#8a4b00; font-weight:600;")
        ll.addWidget(b_line)
        ll.addWidget(b_label)
        ll.addStretch()
        sl.addWidget(legend_box)
        self.tabs.addTab(spatial, "Visualization")
        comparison = QWidget()
        cv = QVBoxLayout(comparison)
        cv.addWidget(
            QLabel(
                "Individual heap volumes "
                "(signed net; fill shown as positive magnitude)."
            )
        )
        self.comparison = ComparisonWidget()
        chart_scroll = QScrollArea()
        chart_scroll.setWidgetResizable(True)
        chart_scroll.setWidget(self.comparison)
        cv.addWidget(chart_scroll, 1)
        self.tabs.addTab(comparison, "Comparison")
        self.tabs.addTab(qc_page, "Quality Control")
        exports = QWidget()
        el = QVBoxLayout(exports)
        self.export_info = QLabel("Calculate volumes before exporting.")
        self.export_info.setWordWrap(True)
        el.addWidget(self.export_info)
        self.export_options = {}
        for key, label in [
            ("CSV", "CSV — Volume Statistics"),
            ("JSON", "JSON — Analysis Data"),
            ("GeoTIFF", "GeoTIFF — Elevation Difference"),
            ("GeoPackage", "GeoPackage — Heap Volume Layer"),
            ("HTML", "HTML — Analysis Report"),
            ("PDF", "PDF — Analysis Report"),
        ]:
            cb = QCheckBox(label)
            cb.setChecked(True)
            cb.setEnabled(False)
            self.export_options[key] = cb
            el.addWidget(cb)
        self.export_button = QPushButton("Choose Folder And Export")
        self.export_button.setEnabled(False)
        self.export_button.clicked.connect(self.export_results)
        el.addWidget(self.export_button)
        el.addStretch()
        self.tabs.addTab(exports, "Exports")
        self.snapshot = None
        self.log_lines = []
        self.log_page = QWidget()
        log_layout = QVBoxLayout(self.log_page)
        log_buttons = QHBoxLayout()
        log_buttons.addStretch()
        for title, action in [
            ("Copy Log", self.copy_log),
            ("Save Log", self.save_log),
            ("Clear Log", self.clear_log),
        ]:
            button = QPushButton(title)
            button.clicked.connect(action)
            log_buttons.addWidget(button)
        log_layout.addLayout(log_buttons)
        self.log = QTextEdit()
        self.log.setReadOnly(True)
        log_layout.addWidget(self.log, 1)
        self.tabs.addTab(self.log_page, "Processing Log")
        footer = QLabel("Heap<i>Metrics</i> v1.0.0")
        footer.setObjectName("footer")
        layout.addWidget(footer)
        for combo in (self.heap, self.base):
            combo.layerChanged.connect(self.reset)
        self.polygons.layerChanged.connect(self.polygon_changed)
        self.mode.currentIndexChanged.connect(self.reset)
        self.polygon_changed(self.polygons.currentLayer())
        # Keep the outer window independent of the minimum size of its contents.
        # Scrollbars appear when a smaller window cannot fit the controls.
        screen = self.screen() or QApplication.primaryScreen()
        if screen:
            available = screen.availableGeometry()
            self.resize(
                min(1240, max(520, available.width() - 70)),
                min(820, max(360, available.height() - 100)),
            )

    def polygon_changed(self, layer):
        if self._selection_layer is not None:
            with suppress(TypeError, RuntimeError):
                self._selection_layer.selectionChanged.disconnect(
                    self.selection_changed
                )
        self._selection_layer = layer
        if layer is not None:
            layer.selectionChanged.connect(self.selection_changed)
        self.update_selection_label()
        self.reset()

    def selection_changed(self, *args):
        self.update_selection_label()
        if self.mode.currentIndex() == 1:
            self.reset()

    def update_selection_label(self):
        layer = self.polygons.currentLayer()
        self.selection_label.setText(
            f"{layer.selectedFeatureCount()} selected" if layer else "0 selected"
        )
        self.map_button.setEnabled(layer is not None)
        self.clear_selection_button.setEnabled(layer is not None)

    def clear_selection(self):
        layer = self.polygons.currentLayer()
        if layer:
            layer.removeSelection()

    def start_map_selection(self):
        layer = self.polygons.currentLayer()
        if layer is None or not layer.isValid() or not layer.crs().isValid():
            self.status.setText("Select a valid polygon layer first.")
            return
        if self._map_tool is not None:
            return
        canvas = self.iface.mapCanvas()
        self.mode.setCurrentIndex(1)
        self._previous_tool = canvas.mapTool()
        self.iface.setActiveLayer(layer)
        node = QgsProject.instance().layerTreeRoot().findLayer(layer.id())
        if node is not None:
            node.setItemVisibilityCheckedParentRecursive(True)
        tool = HeapMapTool(canvas, layer.id())
        self._map_tool = tool
        tool.finished.connect(self.finish_map_selection)
        tool.deactivated.connect(self.map_tool_deactivated)
        tool.feedback.connect(self.map_feedback)
        self.hide()
        canvas.setMapTool(tool)
        canvas.setFocus()
        self.map_feedback(
            "Left-click heaps to toggle selection. Right-click or Esc to return."
        )

    def map_feedback(self, message):
        self.iface.mainWindow().statusBar().showMessage(message, 10000)

    def map_tool_deactivated(self):
        self.finish_map_selection(restore=False)

    def finish_map_selection(self, restore=True, reopen=True):
        tool = self._map_tool
        if tool is None:
            return
        previous = self._previous_tool
        self._map_tool = None
        self._previous_tool = None
        with suppress(RuntimeError, TypeError):
            tool.deactivated.disconnect(self.map_tool_deactivated)
        canvas = self.iface.mapCanvas()
        if restore and canvas.mapTool() == tool:
            try:
                if previous is not None:
                    canvas.setMapTool(previous)
                else:
                    canvas.unsetMapTool(tool)
            except RuntimeError:
                canvas.unsetMapTool(tool)
        if hasattr(tool, "cleanup"):
            tool.cleanup()
        tool.deleteLater()
        if reopen:
            self.update_selection_label()
            self.show()
            self.raise_()
            self.activateWindow()

    @staticmethod
    def stat_icon(key):
        from qgis.PyQt.QtCore import QPointF
        from qgis.PyQt.QtGui import QPainterPath

        pix = QPixmap(168, 104)
        pix.setDevicePixelRatio(2)
        pix.fill(Qt.transparent)
        painter = QPainter(pix)
        painter.setRenderHint(QPainter.Antialiasing, True)
        pen = QPen(QColor("#00568F"), 1.6)
        pen.setJoinStyle(Qt.RoundJoin)
        pen.setCapStyle(Qt.RoundCap)
        painter.setPen(pen)
        painter.setBrush(QColor("#DCECF8"))
        if key == "heaps":
            for x in (3, 29, 55):
                path = QPainterPath(QPointF(x, 40))
                path.cubicTo(x + 5, 34, x + 8, 17, x + 13, 17)
                path.cubicTo(x + 18, 17, x + 22, 34, x + 25, 40)
                path.closeSubpath()
                painter.drawPath(path)
            painter.drawLine(2, 42, 82, 42)
        elif key == "footprint_m2":
            path = QPainterPath(QPointF(9, 22))
            path.cubicTo(9, 15, 28, 9, 39, 7)
            path.cubicTo(49, 5, 72, 12, 75, 19)
            path.cubicTo(80, 29, 77, 36, 70, 39)
            path.cubicTo(56, 45, 45, 47, 35, 44)
            path.cubicTo(21, 42, 10, 39, 9, 32)
            path.closeSubpath()
            painter.drawPath(path)
            painter.save()
            painter.setClipPath(path)
            painter.setPen(QPen(QColor("#80ADC9"), 0.85))
            for x in (13, 27, 41, 55, 69):
                painter.drawLine(x, 8, x + 10, 46)
            for y in (17, 25, 33, 41):
                painter.drawLine(8, y, 78, y - 4)
            painter.restore()
        else:
            path = QPainterPath(QPointF(5, 40))
            path.cubicTo(18, 38, 25, 24, 32, 17)
            path.cubicTo(38, 9, 45, 9, 51, 16)
            path.cubicTo(62, 27, 69, 37, 79, 40)
            path.closeSubpath()
            painter.drawPath(path)
            painter.setPen(QPen(QColor("#D97706"), 1.6))
            painter.drawLine(4, 40, 80, 40)
            painter.setPen(pen)
            painter.drawLine(43, 17, 43, 36)
            painter.drawLine(39, 21, 43, 17)
            painter.drawLine(47, 21, 43, 17)
            painter.drawLine(39, 32, 43, 36)
            painter.drawLine(47, 32, 43, 36)
        painter.end()
        return pix

    def reset(self, *args):
        self.status.setText("Not validated")
        self.status.setStyleSheet("")
        self.set_log([])
        self.clear_results()

    def clear_results(self):
        self.snapshot = None
        self.clear_transect()
        self.transects = {}
        self.result_layer_id = None
        self.elapsed.setText("Processing time: —")
        self.profiles = {}
        self.profile_choice.clear()
        self.profile_choice.addItem("Select A Heap", None)
        self.comparison.set_rows([])
        self.export_button.setEnabled(False)
        for cb in self.export_options.values():
            cb.setEnabled(False)
        self.export_info.setText("Calculate volumes before exporting.")
        self.results.setRowCount(0)
        self.profile.set_data(None)
        self.spatial_info.setText(
            "Enable spatial visualization and calculate volumes to create map layers."
        )
        for v in list(self.cards.values()) + list(self.stats.values()):
            v.setText("—")
        for k, indicator in self.indicators.items():
            indicator.setPixmap(self.stat_icon(k))
        self.coverage.setValue(0)
        self.coverage.setFormat("Not calculated")
        self.qc.setText("No results yet")
        self.qc.setStyleSheet("")
        self.total_label.setText("Aggregate total: —")

    def check(self):
        self.clear_results()
        try:
            lines, ok = validate(
                self.heap.currentLayer(),
                self.base.currentLayer(),
                self.polygons.currentLayer(),
                self.mode.currentIndex() == 1,
            )
        except Exception as exc:
            lines, ok = [f"ERROR: {exc}"], False
        self.set_log(lines)
        self.tabs.setCurrentWidget(self.log_page)
        self.status.setText("Input checks passed" if ok else "Input checks failed")
        self.status.setStyleSheet(
            "font-weight:bold;color:" + ("#00568F" if ok else "#b91c1c")
        )

    def show_results(self, rows, total):
        rows = [dict(row, **area_statistics(row)) for row in rows]
        total = dict(total, **area_statistics(total))
        for key, label in self.cards.items():
            label.setText(number(convert(key, total[key], self.units)))
            self.card_units[key].setText(self.units[2])
        for key, label in self.stats.items():
            label.setText(
                f"{len(rows):,}"
                if key == "heaps"
                else number(
                    convert(key, total.get(key), self.units),
                    0
                    if key == "valid_pixels"
                    else 6
                    if key in ("area_delta_m2", "area_delta_pct")
                    else 4
                    if key.endswith("_dh_m")
                    else 2,
                )
            )
        for name, original in self.stat_names.values():
            name.setText(
                original.replace("m²", self.units[1]).replace(
                    "(m)", "(" + self.units[0] + ")"
                )
            )
        self.results.setHorizontalHeaderLabels(
            [
                label.replace("m³", self.units[2])
                .replace("m²", self.units[1])
                .replace("Δh m", "Δh " + self.units[0])
                for _, label in self.fields
            ]
        )
        coverage = total["coverage_pct"]
        self.coverage.setValue(round(coverage * 100) if coverage is not None else 0)
        self.coverage.setFormat(
            number(coverage, 2) + "%" if coverage is not None else "N/A"
        )
        self.qc.setText(
            quality_summary(rows, total)
            + (
                " — Incomplete raster extent or valid elevation coverage."
                if any(
                    (r.get("extent_coverage_pct") or 0) < 99.999999
                    or (r.get("coverage_pct") or 0) < 100
                    for r in rows
                )
                else ""
            )
        )
        self.qc.setStyleSheet(
            "font-weight:bold;color:"
            + (
                "#00568F"
                if total["qc_status"] == "OK"
                and all(r["qc_status"] == "OK" for r in rows)
                else "#b45309"
            )
        )
        self.results.setSortingEnabled(False)
        self.results.setRowCount(len(rows))
        for i, row in enumerate(rows):
            for j, (key, _) in enumerate(self.fields):
                value = (
                    row[key]
                    if key in ("heap_id", "qc_status")
                    else convert(key, row[key], self.units)
                )
                if key in ("heap_id", "qc_status"):
                    item = QTableWidgetItem(str(value))
                else:
                    item = NumericItem(
                        number(
                            value,
                            0
                            if key == "valid_pixels"
                            else 8
                            if key.endswith("_m3")
                            else 4,
                        )
                    )
                    item.setData(Qt.UserRole, value)
                    item.setTextAlignment(Qt.AlignCenter)
                item.setTextAlignment(Qt.AlignCenter)
                self.results.setItem(i, j, item)
        self.results.setSortingEnabled(True)
        self.total_label.setText(
            "Aggregate (union)  |  Cut: "
            + number(convert("cut_m3", total["cut_m3"], self.units), 2)
            + " "
            + self.units[2]
            + "  |  Fill: "
            + number(convert("fill_m3", total["fill_m3"], self.units), 2)
            + " "
            + self.units[2]
            + "  |  Net: "
            + number(convert("net_m3", total["net_m3"], self.units), 2)
            + " "
            + self.units[2]
        )

    def calculate(self):
        self.clear_results()
        started = perf_counter()
        history = ProcessingLog()
        self.set_log([])
        history("STEP 01 — Analysis initialization")
        history(
            "Selection: "
            + self.mode.currentText()
            + "; pixel-centre method; internal SI units."
        )
        self.run_button.setEnabled(False)
        QApplication.setOverrideCursor(Qt.WaitCursor)
        try:
            visual = {}

            def add_visualization(*args):
                try:
                    folder, _, polygon_id = create_layers(*args, on_log=history)
                    visual.update(folder=folder, polygon_id=polygon_id)
                    self.result_layer_id = polygon_id
                    update_labels(
                        QgsProject.instance().mapLayer(polygon_id), self.units[2]
                    )
                except Exception as exc:
                    visual["error"] = str(exc)
                    history("WARNING: Spatial visualization failed: " + str(exc))

            rows, total, _lines = run_analysis(
                self.heap.currentLayer(),
                self.base.currentLayer(),
                self.polygons.currentLayer(),
                self.mode.currentIndex() == 1,
                on_visualize=add_visualization if self.visualize.isChecked() else None,
                on_profile=lambda label, a, b, valid, dx: self.profiles.update(
                    {label: profile_data(a, b, valid, dx)}
                ),
                on_transect=lambda label, coords: self.transects.update(
                    {label: coords}
                ),
                on_log=history,
            )
            history("STEP 07 — Results dashboard and export preparation")
            self.show_results(rows, total)
            self.comparison.unit = self.units[2]
            self.comparison.set_rows(rows)
            self.profile_choice.clear()
            self.profile_choice.addItem("Select A Heap", None)
            for row in rows:
                self.profile_choice.addItem("Heap " + row["heap_id"], row["heap_id"])
            self.change_profile()
            seconds = perf_counter() - started
            self.elapsed.setText(
                f"Processing time: {seconds:.2f} s (calculation + visualization)"
            )
            history(f"Processing time (calculation and visualization): {seconds:.3f} s")
            if "folder" in visual:
                self.spatial_info.setText(
                    "Map layers added to QGIS. Output files: " + visual["folder"]
                )
                history("Visualization files: " + visual["folder"])
            elif "error" in visual:
                self.spatial_info.setText("Visualization failed: " + visual["error"])
                history("WARNING: Visualization failed: " + visual["error"])
            else:
                self.spatial_info.setText(
                    "Map layer generation disabled for this run. "
                    "Elevation profiles remain available."
                )
            self.snapshot = {
                "rows": [dict(r, **area_statistics(r)) for r in rows],
                "total": dict(total, **area_statistics(total)),
                "folder": visual.get("folder"),
                "log": history.lines,
                "metadata": {
                    "Version": "1.0.0",
                    "Calculated": datetime.now().isoformat(timespec="seconds"),
                    "Heap DEM": self.heap.currentLayer().source(),
                    "Base DEM": self.base.currentLayer().source(),
                    "Polygon layer": self.polygons.currentLayer().source(),
                    "CRS": self.heap.currentLayer().crs().authid(),
                    "Selection": self.mode.currentText(),
                    "Method": "Pixel centre",
                    "Processing seconds": f"{seconds:.3f}",
                },
            }
            self.snapshot["units"] = self.units
            self.snapshot["metadata"]["Display units"] = ", ".join(self.units)
            self.snapshot["visual"] = visual
            self.snapshot["images"] = self.report_images(rows, visual)
            for key, cb in self.export_options.items():
                cb.setEnabled(
                    key not in ("GeoTIFF", "GeoPackage") or bool(visual.get("folder"))
                )
            self.export_button.setEnabled(True)
            self.export_info.setText(
                "Export the completed analysis snapshot. "
                "Spatial exports require successful visualization. "
                "Recalculate after editing inputs."
            )
            history(
                "Dashboard, individual profile selector, "
                "comparison chart and QC populated; export enabled."
            )
            history(
                f"STEP 08 — Analysis summary: {len(rows)} heaps; "
                f"elapsed {perf_counter() - started:.3f} s "
                "including report preparation."
            )
            history(
                "WARNING: Calculation completed; spatial visualization failed."
                if "error" in visual
                else "SUCCESS: Calculation completed; inspect QC flags."
            )
            self.set_log(self.snapshot["log"])
            self.tabs.setCurrentIndex(0)
            self.status.setText(
                "Calculation complete — visualization failed; inspect log"
                if "error" in visual
                else "Calculation complete — inspect QC flags"
            )
            self.status.setStyleSheet(
                "font-weight:bold;color:"
                + ("#b45309" if "error" in visual else "#00568F")
            )
        except Exception as exc:
            history("ERROR: " + str(exc))
            self.clear_results()
            self.set_log(history.lines)
            self.tabs.setCurrentWidget(self.log_page)
            self.status.setText("Calculation failed")
            self.status.setStyleSheet("font-weight:bold;color:#b91c1c")
        finally:
            QApplication.restoreOverrideCursor()
            self.run_button.setEnabled(True)

    def export_results(self):
        if self.snapshot is None:
            return
        formats = [
            k
            for k, cb in self.export_options.items()
            if cb.isEnabled() and cb.isChecked()
        ]
        if not formats:
            QMessageBox.warning(
                self, "HeapMetrics", "Select at least one export format."
            )
            return
        destination = QFileDialog.getExistingDirectory(self, "Choose export directory")
        if not destination:
            return
        export_history = ProcessingLog()

        def export_event(message):
            export_history(message)
            self.snapshot["log"].append(export_history.lines[-1])
            self.log_lines.append(export_history.lines[-1])

        try:
            export_event(
                "STEP 09 — Export generation (elapsed times restart for each export)"
            )
            if any(f in ("HTML", "PDF") for f in formats):
                self.snapshot["images"] = self.report_images(
                    self.snapshot["rows"], self.snapshot["visual"]
                )
            folder = export_snapshot(
                self.snapshot, destination, formats, on_log=export_event
            )
            export_event("SUCCESS: Export completed, including processing_log.txt.")
            self.set_log(self.log_lines)
            self.export_info.setText("Export complete: " + str(folder))
            QMessageBox.information(
                self, "HeapMetrics", "Export complete:\n" + str(folder)
            )
        except Exception as exc:
            export_event("ERROR: Export failed: " + str(exc))
            self.set_log(self.log_lines)
            QMessageBox.warning(self, "HeapMetrics", "Export failed: " + str(exc))

    def browse_input(self, combo, polygon):
        settings = QSettings()
        folder = settings.value("HeapMetrics/lastInputDirectory", "", type=str)
        filters = (
            "Polygon files (*.shp *.gpkg *.geojson *.json);;All files (*)"
            if polygon
            else "Elevation rasters (*.tif *.tiff *.img *.vrt);;All files (*)"
        )
        filename, _ = QFileDialog.getOpenFileName(
            self, "Open input dataset", folder, filters
        )
        if not filename:
            return
        try:
            uri = filename
            if polygon and Path(filename).suffix.lower() == ".gpkg":
                from osgeo import ogr
                from qgis.PyQt.QtWidgets import QInputDialog

                ds = ogr.Open(filename, 0)
                if ds is None:
                    raise ValueError("Cannot open GeoPackage.")
                names = [
                    layer.GetName()
                    for layer in ds
                    if ogr.GT_Flatten(layer.GetGeomType())
                    in (ogr.wkbPolygon, ogr.wkbMultiPolygon)
                ]
                ds = None
                if not names:
                    raise ValueError("No polygon layers found in GeoPackage.")
                name = names[0]
                if len(names) > 1:
                    name, ok = QInputDialog.getItem(
                        self, "Choose polygon layer", "Layer", names, 0, False
                    )
                    if not ok:
                        return
                uri = filename + "|layername=" + name
            candidate = (
                QgsVectorLayer(uri, Path(filename).stem, "ogr")
                if polygon
                else QgsRasterLayer(uri, Path(filename).stem, "gdal")
            )
            if not candidate.isValid() or (
                polygon and candidate.geometryType() != QgsWkbTypes.PolygonGeometry
            ):
                raise ValueError(
                    "File is not a valid "
                    + ("polygon layer" if polygon else "raster")
                    + "."
                )
            project = QgsProject.instance()
            layer = None
            for existing in project.mapLayers().values():
                if type(existing) is not type(candidate):
                    continue
                a, _, suffix = existing.source().partition("|")
                b, _, other = uri.partition("|")
                if (
                    Path(a).resolve() == Path(b).resolve()
                    and suffix == other
                    and existing.isValid()
                ):
                    layer = existing
                    break
            if layer is None:
                layer = project.addMapLayer(candidate)
            combo.setLayer(layer)
            settings.setValue(
                "HeapMetrics/lastInputDirectory", str(Path(filename).parent)
            )
        except Exception as exc:
            QMessageBox.warning(self, "HeapMetrics", str(exc))

    def clear_transect(self):
        if self.transect_id:
            project = QgsProject.instance()
            if project.mapLayer(self.transect_id):
                project.removeMapLayer(self.transect_id)
            self.transect_id = None

    def change_profile(self, *args):
        key = self.profile_choice.currentData()
        if key != getattr(self, "_active_profile_key", None):
            self.clear_transect()
        self._active_profile_key = key
        if hasattr(self, "profile"):
            self.profile.unit = self.units[0]
            self.profile.set_data(self.profiles.get(key))
        self.transect_button.setEnabled(key is not None and key in self.transects)

    def zoom_selected(self):
        row = self.results.currentRow()
        item = self.results.item(row, 0)
        layer = self.polygons.currentLayer()
        if item is None or layer is None:
            return
        try:
            feature = layer.getFeature(int(item.text()))
            if not feature.isValid():
                raise ValueError("Feature no longer exists; recalculate.")
            canvas = self.iface.mapCanvas()
            tx = QgsCoordinateTransform(
                layer.crs(),
                canvas.mapSettings().destinationCrs(),
                QgsProject.instance(),
            )
            rect = tx.transformBoundingBox(feature.geometry().boundingBox())
            rect.scale(1.25)
            canvas.setExtent(rect)
            canvas.refresh()
            self.hide()
        except Exception as exc:
            QMessageBox.warning(self, "HeapMetrics", str(exc))

    def report_images(self, rows, visual):
        from qgis.PyQt.QtCore import QBuffer, QByteArray, QIODevice

        def encode(pix):
            data = QByteArray()
            buf = QBuffer(data)
            buf.open(QIODevice.WriteOnly)
            pix.save(buf, "PNG")
            buf.close()
            return bytes(data)

        images = {}
        try:
            for i in range(0, len(rows), 10):
                widget = ComparisonWidget()
                widget.unit = self.units[2]
                widget.set_rows(rows[i : i + 10])
                widget.resize(max(850, widget.minimumWidth()), 340)
                images[f"Volume comparison {i // 10 + 1}"] = encode(widget.grab())
                widget.deleteLater()
            key = self.profile_choice.currentData()
            if key is not None and self.profiles.get(key) is not None:
                widget = ProfileWidget()
                widget.resize(850, 320)
                widget.unit = self.units[0]
                widget.set_data(self.profiles[key])
                images[f"Heap {key} elevation profile (blue: heap; orange: base)"] = (
                    encode(widget.grab())
                )
                widget.deleteLater()
            if visual.get("folder"):
                project = QgsProject.instance()
                poly = project.mapLayer(visual.get("polygon_id"))
                raster = next(
                    (
                        layer
                        for layer in project.mapLayers().values()
                        if layer.source()
                        == str(Path(visual["folder"]) / "difference.tif")
                    ),
                    None,
                )
                if poly and raster:
                    settings = QgsMapSettings()
                    settings.setLayers([poly, raster])
                    settings.setDestinationCrs(poly.crs())
                    settings.setOutputSize(QSize(850, 480))
                    rect = QgsRectangle(poly.extent())
                    rect.scale(1.1)
                    settings.setExtent(rect)
                    settings.setBackgroundColor(QColor("white"))
                    job = QgsMapRendererParallelJob(settings)
                    job.start()
                    job.waitForFinished()
                    images["Elevation difference map (m)"] = encode(job.renderedImage())
        except Exception as exc:
            self.snapshot["log"].append("WARNING: Report image generation: " + str(exc))
            self.log_lines.append("WARNING: Report image generation: " + str(exc))
        return images

    def set_log(self, lines):
        self.log_lines = list(lines)
        self.log.setHtml(log_html(self.log_lines))

    def copy_log(self):
        QApplication.clipboard().setText("\n".join(self.log_lines))

    def save_log(self):
        filename, _ = QFileDialog.getSaveFileName(
            self, "Save Processing Log", "processing_log.txt", "Text Files (*.txt)"
        )
        if not filename:
            return
        try:
            Path(filename).write_text(
                "\n".join(self.log_lines) + "\n", encoding="utf-8"
            )
        except Exception as exc:
            QMessageBox.warning(self, "HeapMetrics", str(exc))

    def clear_log(self):
        self.set_log(
            []
        )  # Preserve completed analysis history for report and export provenance.

    def choose_units(self):
        dialog = QDialog(self)
        dialog.setWindowTitle("Measurement units")
        form = QFormLayout(dialog)
        combos = []
        for label, options, current in zip(
            ("Length", "Area", "Volume"),
            (LENGTH, AREA, VOLUME),
            self.units,
            strict=True,
        ):
            cb = QComboBox()
            cb.addItems(list(options))
            cb.setCurrentText(current)
            form.addRow(label, cb)
            combos.append(cb)
        buttons = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        buttons.accepted.connect(dialog.accept)
        buttons.rejected.connect(dialog.reject)
        form.addRow(buttons)
        if dialog.exec_() != QDialog.Accepted:
            return
        self.units = tuple(c.currentText() for c in combos)
        if self.snapshot:
            self.show_results(self.snapshot["rows"], self.snapshot["total"])
            self.comparison.unit = self.units[2]
            self.comparison.set_rows(self.snapshot["rows"])
            self.change_profile()
            layer = (
                QgsProject.instance().mapLayer(self.result_layer_id)
                if self.result_layer_id
                else None
            )
            if layer:
                update_labels(layer, self.units[2])
            self.snapshot["units"] = self.units
            self.snapshot["metadata"]["Display units"] = ", ".join(self.units)
            self.snapshot["images"] = self.report_images(
                self.snapshot["rows"], self.snapshot["visual"]
            )

    def start_draw(self):
        if self._map_tool is not None:
            return
        canvas = self.iface.mapCanvas()
        self._previous_tool = canvas.mapTool()
        tool = DrawTool(canvas)
        self._map_tool = tool
        tool.polygon.connect(self.add_drawn)
        tool.finished.connect(self.finish_map_selection)
        tool.deactivated.connect(self.map_tool_deactivated)
        tool.feedback.connect(self.map_feedback)
        self.hide()
        canvas.setMapTool(tool)
        canvas.setFocus()
        self.map_feedback(
            "Left-click vertices; Backspace undo; right-click finish; Esc cancel."
        )

    def add_drawn(self, geom):
        try:
            project = QgsProject.instance()
            crs = self.iface.mapCanvas().mapSettings().destinationCrs()
            layer = project.mapLayer(self.manual_id) if self.manual_id else None
            if layer is None:
                layer = QgsVectorLayer("Polygon", "Manually Drawn Heaps", "memory")
                layer.setCrs(crs)
                layer.dataProvider().addAttributes(
                    [QgsField("heap_name", QVariant.String)]
                )
                layer.updateFields()
                project.addMapLayer(layer)
                self.manual_id = layer.id()
            if crs != layer.crs() and (
                geom.transform(QgsCoordinateTransform(crs, layer.crs(), project)) != 0
            ):
                raise ValueError("Geometry transformation failed.")
            f = QgsFeature(layer.fields())
            f.setGeometry(geom)
            f.setAttributes(["Heap_" + str(layer.featureCount() + 1)])
            if not layer.dataProvider().addFeatures([f])[0]:
                raise RuntimeError("Could not add polygon.")
            layer.updateExtents(True)
            layer.triggerRepaint()
            self.iface.setActiveLayer(layer)
            self.iface.mapCanvas().refresh()
            self.polygons.setLayer(layer)
            self.mode.setCurrentIndex(0)
            self.reset()
        except Exception as exc:
            QMessageBox.warning(self, "HeapMetrics", str(exc))

    def save_drawn(self):
        layer = (
            QgsProject.instance().mapLayer(self.manual_id) if self.manual_id else None
        )
        if layer is None:
            QMessageBox.information(self, "HeapMetrics", "Draw a heap first.")
            return
        name, _ = QFileDialog.getSaveFileName(
            self, "Save Drawn Heaps", "", "GeoPackage (*.gpkg)"
        )
        if not name:
            return
        path = Path(name).with_suffix(".gpkg")
        if path.exists():
            QMessageBox.warning(
                self, "HeapMetrics", "Choose a new file to avoid overwriting data."
            )
            return
        opts = QgsVectorFileWriter.SaveVectorOptions()
        opts.driverName = "GPKG"
        opts.layerName = "drawn_heaps"
        result = QgsVectorFileWriter.writeAsVectorFormatV3(
            layer, str(path), QgsProject.instance().transformContext(), opts
        )
        if result[0] != QgsVectorFileWriter.NoError:
            QMessageBox.warning(self, "HeapMetrics", str(result[1]))
        else:
            QMessageBox.information(self, "HeapMetrics", "Saved: " + str(path))

    def show_transect(self):
        coords = self.transects.get(self.profile_choice.currentData())
        if not coords:
            QMessageBox.information(
                self, "HeapMetrics", "Calculate a valid profile first."
            )
            return
        project = QgsProject.instance()
        old = project.mapLayer(self.transect_id) if self.transect_id else None
        if old:
            project.removeMapLayer(old.id())
        layer = QgsVectorLayer("LineString", "HeapMetrics profile transect", "memory")
        layer.setCrs(self.heap.currentLayer().crs())
        f = QgsFeature()
        f.setGeometry(
            QgsGeometry.fromPolylineXY(
                [QgsPointXY(*coords[:2]), QgsPointXY(*coords[2:])]
            )
        )
        layer.dataProvider().addFeatures([f])
        layer.updateExtents()
        layer.renderer().symbol().setColor(QColor("#D97706"))
        layer.renderer().symbol().setWidth(1)
        project.addMapLayer(layer)
        self.transect_id = layer.id()
        self.hide()
        self.iface.mapCanvas().refresh()

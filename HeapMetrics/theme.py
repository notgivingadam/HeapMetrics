"""Dialog-local styling; does not modify the QGIS application theme."""

from qgis.PyQt.QtGui import QFontDatabase

BLUE = "#00568F"


def font_family():
    return "Roboto" if "Roboto" in QFontDatabase().families() else "Segoe UI"


def stylesheet(family):
    """Return the dialog stylesheet for the selected font family."""
    return """
QDialog {
    background: #FFFFFF;
}
QWidget {
    font-family: "__FONT_FAMILY__";
    font-size: 10pt;
    color: #263746;
}
QFrame#brandHeader {
    background: #00568F;
    border-radius: 6px;
}
QFrame#brandHeader QLabel {
    background: transparent;
    color: white;
}
QLabel#brandTitle {
    font-size: 23pt;
    font-weight: bold;
}
QLabel#versionBadge {
    font-size: 10pt;
    font-weight: bold;
    background: rgba(255,255,255,0.18);
    color: white;
    padding: 4px 10px;
    border-radius: 10px;
}
QLabel#brandSubtitle {
    font-size: 11pt;
}
QLabel#brandLogo {
    background: white;
    border-radius: 5px;
}
QGroupBox {
    background: white;
    border: 1px solid #D4E2EC;
    border-radius: 6px;
    margin-top: 15px;
    padding: 12px 10px 8px 10px;
    font-weight: bold;
}
QGroupBox::title {
    subcontrol-origin: margin;
    subcontrol-position: top left;
    left: 10px;
    padding: 0 5px;
    color: #00568F;
    background: white;
}
QGroupBox QLabel {
    font-weight: normal;
}
QFrame#volumeCard {
    background: #00568F;
    border-radius: 8px;
}
QFrame#volumeCard QLabel {
    color: white;
    background: transparent;
}
QLabel#volumeTitle {
    font-size: 12pt;
    font-weight: bold;
}
QLabel#volumeValue {
    font-size: 24pt;
    font-weight: bold;
}
QLabel#volumeUnit {
    font-size: 11pt;
}
QPushButton {
    background: #00568F;
    color: white;
    border: 1px solid #00568F;
    border-radius: 5px;
    padding: 8px 14px;
    min-height: 20px;
    font-weight: bold;
}
QPushButton#compactInputButton {
    padding: 4px 10px;
    min-height: 18px;
}
QPushButton:hover {
    background: #064775;
}
QPushButton:pressed {
    background: #00375C;
}
QPushButton:disabled {
    background: #DCE7EF;
    color: #617788;
    border-color: #DCE7EF;
}
QComboBox {
    background: white;
    border: 1px solid #B9CDDB;
    border-radius: 4px;
    padding: 5px 8px;
    min-height: 18px;
}
QComboBox:focus, QPushButton:focus {
    border: 2px solid #4B9AD1;
}
QComboBox QAbstractItemView {
    background: white;
    color: #263746;
    selection-background-color: #DCECF8;
    selection-color: #00568F;
}
QTabWidget {
    background: white;
}
QTabWidget::tab-bar {
    alignment: left;
}
QTabBar {
    background: white;
    border: none;
}
QTabWidget::pane {
    border: 1px solid #D4E2EC;
    background: white;
    border-radius: 0;
    top: 0px;
}
QTabBar::tab {
    background: #00568F;
    color: white;
    padding: 10px 18px;
    min-height: 26px;
    font-weight: bold;
    margin: 0px 3px 0px 0px;
    border: 1px solid #FFFFFF;
    border-top-left-radius: 6px;
    border-top-right-radius: 6px;
}
QTabBar::tab:selected {
    background: #00568F;
    color: white;
    font-weight: bold;
    border-bottom: 3px solid #70C3FA;
}
QTabBar::tab:!selected {
    background: #E7F1F8;
    color: #00568F;
    border-bottom: 3px solid transparent;
}
QTabBar::tab:!selected:hover {
    background: #C9E2F4;
    color: #00568F;
}
QTableWidget {
    background: white;
    alternate-background-color: white;
    color: #263746;
    gridline-color: #E2E9EF;
    selection-background-color: #DCECF8;
    selection-color: #00568F;
    border: 1px solid #D4E2EC;
}
QHeaderView::section {
    background: white;
    color: #00568F;
    border: 0;
    border-right: 1px solid #E2E9EF;
    border-bottom: 2px solid #00568F;
    padding: 7px;
    font-weight: bold;
}

QFrame#profileLegend {
    background: #F4F8FB;
    border: 1px solid #D4E2EC;
    border-radius: 8px;
}
QTextEdit {
    background: white;
    border: 1px solid #D4E2EC;
    padding: 8px;
    selection-background-color: #DCECF8;
    selection-color: #00568F;
}
QProgressBar {
    border: 1px solid #D4E2EC;
    border-radius: 5px;
    background: #526B7D;
    text-align: center;
    color: white;
    font-weight: bold;
    min-height: 18px;
}
QProgressBar::chunk {
    background: #00568F;
    color: white;
    border-radius: 4px;
}
QLabel#footer {
    background: #00568F;
    color: white;
    border-radius: 4px;
    padding: 6px;
}
""".replace("__FONT_FAMILY__", str(family))

"""Export an immutable completed analysis snapshot; no recalculation."""

import csv
import json
import shutil
from base64 import b64encode
from datetime import datetime
from html import escape
from pathlib import Path
from time import perf_counter

from .units import DEFAULT, convert, display_key


def converted_record(record, units):
    return {
        display_key(k, units): convert(k, v, units)
        if isinstance(v, (int, float))
        else v
        for k, v in record.items()
    }


def report_html(snapshot):
    units = snapshot.get("units", DEFAULT)
    rows, total = (
        [converted_record(r, units) for r in snapshot["rows"]],
        converted_record(snapshot["total"], units),
    )

    def fmt(v):
        return (
            "N/A"
            if v is None
            else f"{v:,.4f}"
            if isinstance(v, float)
            else escape(str(v))
        )

    def table(records, keys):
        return (
            '<table cellspacing="0" cellpadding="5" width="100%"><tr>'
            + "".join(
                '<th bgcolor="#00568F" style="color:white">' + escape(k) + "</th>"
                for k in keys
            )
            + "</tr>"
            + "".join(
                "<tr>"
                + "".join(
                    '<td align="center" style="border-bottom:1px solid #ddd">'
                    + fmt(r.get(k))
                    + "</td>"
                    for k in keys
                )
                + "</tr>"
                for r in records
            )
            + "</table>"
        )

    logo = b64encode(Path(__file__).with_name("icon.png").read_bytes()).decode("ascii")
    cards = "".join(
        '<td bgcolor="#00568F" align="center" style="color:white"><b>'
        + label
        + '</b><br/><span style="font-size:18pt">'
        + fmt(total.get(display_key(k, units)))
        + "</span><br/>"
        + escape(units[2])
        + "</td>"
        for label, k in [("Cut", "cut_m3"), ("Fill", "fill_m3"), ("Net", "net_m3")]
    )
    meta = "".join(
        "<p><b>" + escape(k) + ":</b> " + escape(str(v)) + "</p>"
        for k, v in snapshot["metadata"].items()
    )
    log = "<br/>".join(escape(str(x)) for x in snapshot["log"])
    images = "".join(
        "<h2>"
        + escape(k)
        + '</h2><p><img width="650" src="data:image/png;base64,'
        + b64encode(v).decode("ascii")
        + '"/></p>'
        for k, v in snapshot.get("images", {}).items()
    )
    return (
        '<html><head><meta charset="utf-8"><style>'
        "body{font-family:Roboto,Segoe UI,sans-serif;color:#263746;"
        "font-size:10pt}h1,h2{color:#00568F}th,td{border:1px solid "
        "#D4E2EC;text-align:center}p{margin:5px 0}</style></head><body>"
        '<img width="150" src="data:image/png;base64,'
        + logo
        + '"/><h1>Heap<i>Metrics</i> | Volume analysis</h1>'
        + meta
        + (
            '<h2>Aggregate volumes (polygon union)</h2><table width="100%" '
            'cellspacing="4" cellpadding="8"><tr>'
        )
        + cards
        + "</tr></table><h2>Individual heaps</h2>"
        + table(
            rows,
            [
                display_key(k, units)
                for k in [
                    "heap_id",
                    "cut_m3",
                    "fill_m3",
                    "net_m3",
                    "footprint_m2",
                    "coverage_pct",
                    "qc_status",
                ]
            ],
        )
        + "<h2>Aggregate statistics</h2>"
        + table(
            [{"metric": k, "value": v} for k, v in total.items()], ["metric", "value"]
        )
        + images
        + (
            "<h2>Method and quality control</h2><p>Pixel-centre masking; "
            "projected areas; compatible metre-based vertical elevations "
            "assumed. Missing data are excluded. Aggregate uses a polygon "
            "union and is not necessarily the sum of individual heaps. "
            "Computational agreement does not establish survey accuracy.</p>"
            "<p>"
        )
        + log
        + "</p></body></html>"
    )


def create_export_folder(destination):
    """Use local export time and atomically avoid overwriting earlier runs."""
    stem = datetime.now().strftime("HeapMetrics_%Y-%m-%d_%H-%M-%S")
    index = 0
    while True:
        folder = Path(destination) / (stem if index == 0 else f"{stem}_{index:02d}")
        try:
            folder.mkdir()
            return folder
        except FileExistsError:
            index += 1


def export_snapshot(snapshot, destination, formats, on_log=None):
    started = perf_counter()
    events = []
    initial_log = list(snapshot["log"])

    def emit(message):
        events.append(f"[export {perf_counter() - started:.3f} s] {message}")
        if on_log is not None:
            on_log(message)

    emit("EXPORT — Selected formats: " + ", ".join(formats))
    destination = Path(destination)
    if not destination.is_dir():
        raise ValueError("Choose an existing output directory.")
    if not formats:
        raise ValueError("Select at least one export format.")
    source = snapshot.get("folder")
    spatial = {"GeoTIFF": "difference.tif", "GeoPackage": "heap_volumes.gpkg"}
    for kind, name in spatial.items():
        if kind in formats and (not source or not (Path(source) / name).is_file()):
            raise ValueError(
                "Spatial files unavailable. Recalculate with spatial "
                "visualization enabled."
            )
    folder = create_export_folder(destination)
    emit(f"Output directory: {folder}")
    try:
        if "CSV" in formats:
            for name, records in [
                ("heap_volumes.csv", snapshot["rows"]),
                ("aggregate.csv", [snapshot["total"]]),
            ]:
                with (folder / name).open("w", newline="", encoding="utf-8-sig") as f:
                    records = [
                        converted_record(r, snapshot.get("units", DEFAULT))
                        for r in records
                    ]
                    keys = list(records[0])
                    w = csv.DictWriter(f, fieldnames=keys)
                    w.writeheader()
                    w.writerows(records)
                emit(f"Saved {name}")
        if "JSON" in formats:
            payload = {k: snapshot[k] for k in ("rows", "total", "metadata", "log")}
            payload["stored_units"] = DEFAULT
            payload["display_units"] = snapshot.get("units", DEFAULT)
            (folder / "summary.json").write_text(
                json.dumps(payload, ensure_ascii=False, indent=2, allow_nan=False),
                encoding="utf-8",
            )
            emit("Saved summary.json")
        for kind, name in spatial.items():
            if kind in formats:
                shutil.copy2(Path(source) / name, folder / name)
                emit(f"Saved {name}")
        if "HTML" in formats or "PDF" in formats:
            html = report_html(snapshot)
            if "HTML" in formats:
                (folder / "report.html").write_text(html, encoding="utf-8")
                emit("Saved report.html")
            if "PDF" in formats:
                from qgis.PyQt.QtCore import QUrl
                from qgis.PyQt.QtGui import QImage, QTextDocument
                from qgis.PyQt.QtPrintSupport import QPrinter

                doc = QTextDocument()
                resources = [Path(__file__).with_name("icon.png").read_bytes()] + list(
                    snapshot.get("images", {}).values()
                )
                for i, data in enumerate(resources):
                    name = f"heapmetrics-image-{i}.png"
                    html = html.replace(
                        "data:image/png;base64," + b64encode(data).decode("ascii"), name
                    )
                    doc.addResource(
                        QTextDocument.ImageResource, QUrl(name), QImage.fromData(data)
                    )
                doc.setHtml(html)
                printer = QPrinter(QPrinter.HighResolution)
                printer.setOutputFormat(QPrinter.PdfFormat)
                printer.setPageSize(QPrinter.A4)
                printer.setOrientation(QPrinter.Landscape)
                printer.setOutputFileName(str(folder / "report.pdf"))
                doc.print_(printer)
                if (
                    not (folder / "report.pdf").is_file()
                    or (folder / "report.pdf").stat().st_size == 0
                ):
                    raise RuntimeError("PDF creation failed.")
                emit("Saved report.pdf")
        emit(f"All requested output files written in {perf_counter() - started:.3f} s.")
        (folder / "processing_log.txt").write_text(
            "\n".join(initial_log + events) + "\nSUCCESS: Export completed.\n",
            encoding="utf-8",
        )
        return folder
    except Exception:
        shutil.rmtree(folder, ignore_errors=True)
        emit("WARNING: Failed export; partial output cleanup attempted.")
        raise

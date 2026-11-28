"""Plain-text event history; timestamps are elapsed monotonic seconds."""

from html import escape
from time import perf_counter


class ProcessingLog:
    def __init__(self):
        self.started = perf_counter()
        self.lines = []

    def __call__(self, message):
        self.lines.append(f"[{perf_counter() - self.started:8.3f} s] {message}")


def log_html(lines):
    result = []
    for line in lines:
        text = str(line)
        body = text.split("] ", 1)[-1] if text.startswith("[") else text
        safe = escape(text)
        if body.startswith(
            (
                "STEP ",
                "Heap DEM:",
                "Base DEM:",
                "Polygon layer:",
                "Heap_",
                "Aggregate calculation",
            )
        ):
            safe = '<b style="color:#00568F">' + safe + "</b>"
        elif body.startswith(("ERROR:", "WARNING:", "SUCCESS:")):
            color = (
                "#b91c1c"
                if body.startswith("ERROR:")
                else "#b45309"
                if body.startswith("WARNING:")
                else "#15803d"
            )
            safe = f'<b style="color:{color}">' + safe + "</b>"
        result.append(safe)
    return '<pre style="white-space:pre-wrap">' + "<br>".join(result) + "</pre>"

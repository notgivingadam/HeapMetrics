"""Results presentation helpers; no change to the volume integration."""


def number(value, decimals=2):
    if value is None:
        return "N/A"
    if round(value, decimals) == 0:
        value = 0.0
    return f"{value:,.{decimals}f}"


def quality_summary(rows, total):
    ok = sum(r["qc_status"] == "OK" for r in rows)
    missing = sum(r["qc_status"] == "NO VALID DATA" for r in rows)
    return (
        f"{len(rows)} heaps | {ok} OK | {len(rows) - ok - missing} partial | "
        f"{missing} without valid data | Aggregate: {total['qc_status']}"
    )


def area_statistics(row):
    valid = row["valid_area_m2"]
    cut = row["cut_area_m2"]
    fill = row["fill_area_m2"]
    footprint = row["footprint_m2"]
    zero = max(0.0, valid - cut - fill) if None not in (valid, cut, fill) else None
    delta = valid - footprint if None not in (valid, footprint) else None
    pct = 100 * delta / footprint if delta is not None and footprint > 0 else None
    return {
        "zero_area_m2": zero,
        "area_delta_m2": delta,
        "area_delta_pct": pct,
    }

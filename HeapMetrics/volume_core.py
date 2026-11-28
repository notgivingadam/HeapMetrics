"""Pure NumPy volume integration, independent of GIS and GUI libraries."""

import numpy as np


def calculate(heap, base, inside, pixel_area):
    if heap.shape != base.shape or heap.shape != inside.shape:
        raise ValueError("Array shapes must match")

    if not np.isfinite(pixel_area) or pixel_area <= 0:
        raise ValueError("Pixel area must be positive")

    h, b = np.ma.asarray(heap), np.ma.asarray(base)

    valid = inside & ~np.ma.getmaskarray(h) & ~np.ma.getmaskarray(b)
    valid &= np.isfinite(h.data) & np.isfinite(b.data)

    d = h.data[valid].astype("float64") - b.data[valid].astype("float64")

    n = int(d.size)

    cut = float(d[d > 0].sum() * pixel_area) if n else None
    fill = float(-d[d < 0].sum() * pixel_area) if n else None

    return {
        "valid_pixels": n,
        "sampled_pixels": int(inside.sum()),
        "valid_area_m2": n * pixel_area,
        "cut_m3": cut,
        "fill_m3": fill,
        "net_m3": cut - fill if n else None,
        "cut_area_m2": int((d > 0).sum()) * pixel_area,
        "fill_area_m2": int((d < 0).sum()) * pixel_area,
        "mean_dh_m": float(d.mean()) if n else None,
        "min_dh_m": float(d.min()) if n else None,
        "max_dh_m": float(d.max()) if n else None,
    }, valid

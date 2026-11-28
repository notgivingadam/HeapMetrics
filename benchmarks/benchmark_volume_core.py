"""Benchmark the NumPy volume kernel; run from the development directory."""

import argparse
import csv
import math
import platform
import statistics
from pathlib import Path
from time import perf_counter

import numpy as np

from HeapMetrics.volume_core import calculate


def benchmark(size, repeats):
    """Time the kernel with fixed, fully valid mixed cut/fill input."""
    base = np.full((size, size), 10, dtype=np.float32)
    heap = base + np.resize(np.array([2, -1, 0, 3], dtype=np.float32), (size, size))
    inside = np.ones((size, size), dtype=bool)
    pixel_area = 0.01
    pixels = size * size
    expected = (pixels * 1.25 * pixel_area, pixels * 0.25 * pixel_area)
    timings = []
    for run in range(repeats + 1):
        start = perf_counter()
        result, valid = calculate(heap, base, inside, pixel_area)
        elapsed = perf_counter() - start
        for key, value in zip(
            ("cut_m3", "fill_m3", "net_m3"),
            (*expected, expected[0] - expected[1]),
            strict=True,
        ):
            if not math.isclose(result[key], value, rel_tol=1e-12, abs_tol=1e-8):
                raise AssertionError(f"{size}: incorrect {key}: {result[key]}")
        if result["valid_pixels"] != pixels or not valid.all():
            raise AssertionError(f"{size}: incorrect validity mask")
        del result, valid
        if run:
            timings.append(elapsed)
    return timings


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--sizes", nargs="+", type=int, default=[256, 512, 1024, 2048, 4096]
    )
    parser.add_argument("--repeats", type=int, default=5)
    args = parser.parse_args()
    if args.repeats < 2 or any(n <= 0 or n % 4 for n in args.sizes):
        parser.error("Use at least two repeats and positive sizes divisible by 4.")
    out = Path("Audit_Reports/08_Performance_Benchmarking")
    out.mkdir(parents=True, exist_ok=True)
    summary = []
    raw = []
    environment = (
        f"Python: {platform.python_version()}\nNumPy: {np.__version__}\n"
        f"Platform: {platform.platform()}\nCPU: {platform.processor()}\n"
        "Scope: NumPy kernel only; input generation and checks excluded.\n"
        "One untimed warm-up per size; Float32 inputs; full Boolean mask.\n"
        "Pixel area: 0.01 m²; repeating differences +2, -1, 0, +3 m.\n"
    )
    print(environment)
    for size in args.sizes:
        times = benchmark(size, args.repeats)
        median = statistics.median(times)
        row = {
            "size": size,
            "pixels": size * size,
            "runs": len(times),
            "mean_s": statistics.mean(times),
            "median_s": median,
            "min_s": min(times),
            "max_s": max(times),
            "sample_stdev_s": statistics.stdev(times),
            "median_pixels_per_s": size * size / median,
            "numerical_check": "PASS",
        }
        summary.append(row)
        raw.extend(
            {"size": size, "run": i, "seconds": t} for i, t in enumerate(times, 1)
        )
        print(f"{size:>5} x {size:<5} median {median:.6f} s | PASS", flush=True)
    for name, rows in [("kernel_summary.csv", summary), ("kernel_runs.csv", raw)]:
        with (out / name).open("w", newline="", encoding="utf-8") as file:
            writer = csv.DictWriter(file, fieldnames=list(rows[0]))
            writer.writeheader()
            writer.writerows(rows)
    (out / "benchmark_environment.txt").write_text(environment, encoding="utf-8")
    print(f"Reports saved in {out.resolve()}")


if __name__ == "__main__":
    main()

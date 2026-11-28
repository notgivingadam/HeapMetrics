# Environment and dependencies

HeapMetrics is a native QGIS plugin. Its runtime dependencies are supplied by QGIS; no additional pip-installed packages are required in the tested installation. The standalone development environment is separate from the QGIS runtime.

## Tested QGIS runtime

| Component | Version |
| --- | --- |
| Operating system | Windows 11 (10.0.26200) |
| Architecture | AMD64 |
| QGIS | 3.44.13-Solothurn |
| Python | 3.12.13 |
| NumPy | 2.4.6 |
| GDAL / OGR | 3.13.2 |
| PROJ | 9.8.1 |
| Qt | 5.15.13 |
| PyQt | 5.15.11 |


### Installation

1. Install QGIS, preferably the tested release for reproduction of the submitted results.
2. In QGIS, open **Plugins > Manage and Install Plugins > Install from ZIP**.
3. Select the HeapMetrics release ZIP, install and enable the plugin.
4. Launch HeapMetrics from its toolbar or plugin menu.

Do not install the development requirements into the bundled QGIS Python environment. Independently replacing its GDAL, Qt, NumPy or PROJ packages can introduce binary compatibility problems.

## Standalone development environment

The earlier development audit recorded Python 3.14.7. The supplied `requirements-dev.txt` pins the following packages:

| Package | Version |
| --- | --- |
| colorama | 0.4.6 |
| iniconfig | 2.3.1 |
| numpy | 2.5.5 |
| packaging | 26.4 |
| pluggy | 1.7.0 |
| Pygments | 2.21.0 |
| pytest | 9.2.0 |
| ruff | 0.17.6 |

From the repository root (the directory containing `HeapMetrics/` and `requirements-dev.txt`), using Windows PowerShell:

```powershell
py -3.14 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements-dev.txt
```

If script activation is blocked, use `.\.venv\Scripts\python.exe` directly, or allow locally created scripts for the current PowerShell process using `Set-ExecutionPolicy -Scope Process RemoteSigned`.

The dependency pins record the tested development environment. They do not pin the operating system, Python installer or QGIS binary distribution; identical results across other environments are not guaranteed.

## Formatting and static checks

The source targets Python 3.12, matching the QGIS runtime.

```powershell
ruff format HeapMetrics --check --target-version py312
ruff check HeapMetrics --select E,F,W,I,B,UP,SIM,C4 --target-version py312
python -m compileall -q HeapMetrics
```

## Automated tests

Run from the repository root:

```powershell
python -m unittest discover -s HeapMetrics/tests -v
```

The expanded suite contains 84 tests, including 23 native QGIS tests. In a standalone environment without PyQGIS/GDAL, the expected outcome is 61 passing tests and 23 skipped tests. Skipped tests do not count as passes.

For native integration testing, open QGIS with the matching plugin source installed, open the Python Console editor, and execute the following. Replace the example path with the actual repository root.

```python
import sys
import unittest
from pathlib import Path

root = Path(r"C:\path\to\repository")
sys.path.insert(0, str(root))
suite = unittest.defaultTestLoader.discover(
    str(root / "HeapMetrics" / "tests"),
)
result = unittest.TextTestRunner(verbosity=2).run(suite)
```

Ensure the installed plugin and repository source are synchronized before running the tests. If QGIS has already imported the installed plugin, verify which source is in use (`HeapMetrics.__file__`) rather than assuming that changing `sys.path` replaces imported modules. Inspect the test summary for failures, errors and skips.

## Computational benchmark

Run the NumPy-only benchmark in the standalone development environment:

```powershell
python -m benchmarks.benchmark_volume_core
```

Benchmark results are machine-dependent. Record the workload, environment, number of repetitions and timing scope when reporting performance. Kernel timings exclude the full QGIS workflow.

## Dependency policy

- Keep QGIS-provided runtime libraries together as a compatible distribution.
- Use `requirements-dev.txt` for standalone development and testing only.
- `requirements.txt` intentionally contains no additional pip requirements for the tested native plugin.
- Re-run static checks, automated tests and native integration tests after dependency upgrades.
- Do not commit `.venv`, Python caches, or machine-specific temporary output directories.

Cross-environment reproducibility and compatibility with other QGIS versions remain future verification tasks.

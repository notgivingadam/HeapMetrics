# Changelog

All notable changes to HeapMetrics are documented in this file.
## v1.0.0 - 2026-11-28

### Final Release

- DEM-based cut, fill and net volume estimation.
- Individual, multiple and aggregate heap analysis.
- Overlap-safe volume calculation using geometric union.
- Interactive heap selection and polygon drawing.
- Spatial visualization and individual elevation profiles.
- Quality control and processing logs.
- CSV, JSON, GeoTIFF, GeoPackage, HTML and PDF exports.
- Expanded automated test suite containing 84 tests.
- Independent numerical validation against QGIS.
- Performance benchmarking and frozen development dependencies.
- Comprehensive installation and usage documentation.

### Code Quality Improvements

- Standardized formatting across 18 Python files using Ruff.
- Resolved all 67 outstanding lint violations identified after initial formatting.
- Improved variable naming, conditional statements, import organization and dictionary construction.
- Improved processing log readability and stylesheet organization.
- Preserved compatibility with the QGIS Python 3.12 runtime.

### Automated Testing

- Passed full-package Ruff formatting checks.
- Passed all selected Ruff lint checks with zero remaining violations.
- Successfully compiled all Python modules.
- Passed all seven existing automated unit tests.

### QGIS Integration Testing

- Verified plugin installation, initialization and lifecycle operations.
- Verified individual, multiple and all-heap selection modes.
- Verified manual polygon drawing and volume calculation.
- Verified spatial visualization, elevation profiles and volume comparison charts.
- Verified measurement unit conversions and processing logs.
- Verified CSV, JSON, GeoTIFF, GeoPackage, HTML and PDF exports through manual testing.
- Completed input validation and error-handling tests.

### Numerical Validation

- Reproduced the independently validated aggregate net volume of 28,643.260121503037 m³.
- Verified consistent individual heap results across single, multiple and all-heap selections.
- Verified aggregate volume and raster pixel count consistency.
- Verified cross-selection CSV and JSON export consistency.
- Recorded identical numerical results across ten consecutive calculations during manual testing.
- Retained the pixel-centre raster integration and polygon union methodologies.

### Preliminary Performance Observations

| Selection | Calculation and visualization time |
|---|---:|
| One heap | 0.600 s |
| Two heaps | 0.983 s |
| All three heaps | 1.136 s |

These timings represent individual observed runs and are not formal scalability benchmarks.



### Features

No new user-facing features were introduced in this release. The focus was code quality, numerical correctness, stability and validation.

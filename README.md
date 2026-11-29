<h1>
  <img src="HeapMetrics/icon.png" width="45" valign="middle" alt="HeapMetrics Logo">
  Heap<i>Metrics</i>
</h1>

**Heap Volume Analysis in QGIS**

Cut, Fill and Net volume estimation from elevation rasters (DEMs) and polygon boundaries.

HeapMetrics is a desktop QGIS plugin for cut, fill and net volume estimates related to stockpile and earthwork measurements. It compares a heap surface DEM against a reference base DEM within user-selected footprints (polygons), reports the individual and aggregate volumes, and produces spatial and tabular outputs for inspection. The workflow runs locally without a server or basemap service and does not modify the source datasets.

**[Download the plugin from GitHub Releases](https://github.com/notgivingadam/HeapMetrics/releases)** · [Install from source](#method-2--install-from-repository-source-windows) · [Installation instructions](#2-installation-and-usage)

If the release asset is not yet available, use the source installation method below.

## Application Preview

![HeapMetrics overview dashboard](docs/images/overview.png)

*Aggregate cut, fill and net volume statistics for the selected heaps.*

## 1. Problem and solution

Manually clipping elevation rasters (DEMs) and calculating surface volumes for multiple heaps is repetitive and can produce inconsistent masks and volume measurements. HeapMetrics brings validation, calculation, visualization, quality control and export into one workflow. It accepts existing polygon features or manually drawn boundaries as input, and calculates heap-wise elevation differences, individual Cut, Fill and Net volumes as well as the aggregate Cut, Fill and Net volumes for the heaps.  

### Features

- Process all heaps or selected features - user can select boundaries directly on the map or draw new polygons.
- Inspect Cut, Fill, Net volume, heap polygons, valid raster area, elevation statistics and coverage.
- Generate a clipped (masked), signed elevation-difference GeoTIFF and a styled GeoPackage for per-heap results.
- Review individual elevation profiles, comparison charts and detailed processing logs.
- Export CSV, JSON, GeoTIFF, GeoPackage, HTML and PDF.
- Change display units without changing internal SI measurements.

## 2. Installation and usage

### Requirements

The tested runtime is **QGIS 3.44.13-Solothurn on Windows 11 (AMD64)**, with bundled Python 3.12.13, NumPy 2.4.6, GDAL/OGR 3.13.2, PROJ 9.8.1, Qt 5.15.13 and PyQt 5.15.11. No additional pip packages are required in this QGIS installation. These are tested versions, not minimum supported versions. See [ENVIRONMENT.md](ENVIRONMENT.md) for the environment and development setup.

### Method 1 — Install from GitHub Releases (recommended)

1. Open [GitHub Releases](https://github.com/notgivingadam/HeapMetrics/releases) and download `HeapMetrics_v1.0.0.zip` from the Assets section of the v1.0.0 release, once published. Keep the ZIP intact. If it is not listed, use Method 2 below.
2. Open QGIS and select **Plugins → Manage and Install Plugins → Install from ZIP**.
3. Browse to `HeapMetrics_v1.0.0.zip` and click **Install Plugin**.
4. If needed, enable HeapMetrics under **Plugins → Manage and Install Plugins → Installed**.
5. Open HeapMetrics from its toolbar or plugin menu, then follow the input preparation and calculation steps below.

> **Important:** Do not install GitHub's automatically generated `Source code (zip)` or the ZIP obtained through **Code → Download ZIP** directly in QGIS. These archives contain the entire repository, not the standalone plugin package. The installable ZIP must contain `HeapMetrics/metadata.txt` and `HeapMetrics/__init__.py` directly under the top-level `HeapMetrics/` folder.

### Method 2 — Install from repository source (Windows)

If the release ZIP is unavailable, install the plugin from the repository source:

1. On the [repository page](https://github.com/notgivingadam/HeapMetrics), select **Code → Download ZIP** and extract `HeapMetrics-main.zip`.
2. Locate the inner `HeapMetrics` folder containing `metadata.txt`, `__init__.py`, `icon.png` and the Python modules.
3. Close QGIS. Press **Windows + R**, enter `%APPDATA%\QGIS\QGIS3\profiles\default\python\plugins` and press Enter. For a different QGIS profile, use that profile's `python/plugins` directory instead.
4. Copy only the inner `HeapMetrics` folder into the plugins directory (create the directory if needed). If replacing an existing installation, back it up outside the plugins directory first. The final path must be `plugins/HeapMetrics/metadata.txt`, not `plugins/HeapMetrics-main/HeapMetrics/metadata.txt`.
5. Restart QGIS, open **Plugins → Manage and Install Plugins → Installed**, and enable HeapMetrics.
6. Launch HeapMetrics from the toolbar or Plugins menu.

Both methods use QGIS's bundled runtime. No separate server, command-line execution of the plugin, or additional pip installation is required in the tested environment. Users will need the Heap DEM, Base DEM and polygon boundaries to perform an analysis.

### Prepare inputs

| Input | Description |
|---|---|
| Heap DEM | Raster representing the measured heap surface |
| Base DEM | Raster representing the reference surface below, above or around the heap |
| Polygon layer | Footprints representing the heaps to be measured |

Use aligned, north-up rasters with matching CRS, dimensions, origin and resolution, a projected metre-based grid and default raster scale/offset. Both elevation surfaces must use metres and compatible vertical datums. The plugin checks spatial metadata but cannot yet independently verify the physical vertical reference. Polygon CRS may differ and the polygons are transformed to the raster CRS in memory. Polygon Z coordinates are not used for integration.

### Calculate volumes

1. Select existing QGIS layers or browse to local raster and polygon files. For a GeoPackage, select the relevant polygon table.
2. Choose all heap features or selected heap features. For map selection, click inside a heap to toggle it and then right-click or Escape to return to the dialog. 
3. Alternatively, to draw a heap polygon: left-click to add vertices, Backspace to undo, right-click to finish, Escape to cancel. Save temporary drawn boundaries to a GeoPackage before closing the project if they are needed later for analysis.
4. Click **Validate Inputs** to resolve any errors and review warnings.
5. Keep spatial visualization enabled for map outputs, or disable it for statistics-only. Click **Calculate Volumes**.
6. Inspect the **Overview**, **Heap Details**, **Visualization**, **Comparison**, **Quality Control** and **Processing Log** tabs. Choose a heap explicitly in the Visualization dropdown to display its east–west elevation profile. Double-click a heap result to zoom to it.
7. Use **Units** to change display units. Recalculate after modifying the input data or selected features.
8. Open **Exports**, select formats and choose an existing destination folder. Each export creates a unique `HeapMetrics_YYYY-MM-DD_HH-MM-SS` directory.

### Interactive heap selection

| Individual heap selection | Multiple heap selection |
|---|---|
| ![Individual heap selection](docs/images/individual_heap_selection.png) | ![Multiple heap selection](docs/images/multiple_heap_selection.png) |

*Select one or multiple heap polygons directly in QGIS.*

### Individual heap analysis

![Individual heap details](docs/images/heap_details.png)

*Per-heap volume and area measurements.*

### Volume comparison

![Heap volume comparison](docs/images/comparison.png)

*Comparison of individual heap measurements.*

### Spatial visualization and elevation profiles

![HeapMetrics visualization](docs/images/visualization.png)

*Visualization interface for spatial outputs and individual elevation profiles.*

### Quality control

![HeapMetrics quality control](docs/images/quality_control.png)

*Coverage statistics and area discrepancy details.*

### Processing history and logging

![HeapMetrics processing log](docs/images/processing_log.png)

*Detailed, step-wise processing history for errpr tracking and debugging.*

### Exporting results

![HeapMetrics export interface](docs/images/exports.png)

*Available export formats and destination controls.*

### Outputs

| Output | Contents |
|---|---|
| `heap_volumes.csv` | Individual measurements in selected display units |
| `aggregate.csv` | Union-based aggregate statistics (all heaps) in selected display units |
| `summary.json` | SI unit measurements, metadata and available log history |
| Difference GeoTIFF | Elevation difference raster (signed) for all heaps|
| Heap GeoPackage | 2D polygon copies with individual volume calculation results as attributes (in SI units) |
| HTML / PDF | Report with measurements, QC, assumptions and available snapshots |
| `processing_log.txt` | Analysis history and export events |

Spatial exports require a successful visualization run. PDF rendering uses Qt printing. Previously generated map groups and local visualization files are retained so saved projects can reopen them. Users can remove unecessary layers and files manually. JSON and report histories show events available when each file is written.

## 3. Methodology and technical choices

For each raster cell whose centre lies within the selected heap polygon and for which both DEM values are valid:

- Elevation difference: `d = heap_elevation - base_elevation`.
- Pixel area: `A = abs(GT[1] * GT[5])` for the supported north-up grid.
- Cut volume: `A * sum(max(d, 0))`.
- Fill volume (positive magnitude): `A * sum(max(-d, 0))`.
- Net volume: `cut - fill`.

NoData and nonfinite inputs are excluded. Zero measured volume is distinct from unavailable measurements (`None` / N/A). Individual polygons are processed separately while the aggregate is integrated over their geometric union rather than the sum of individual volumes.

Coverage inside the raster is - valid sampled pixels divided by sampled pixels. Extent coverage measures the footprint area intersecting the raster extent relative to its total area. The signed difference between raster-derived and vector footprint areas is a diagnostic and not a direct measure of volume error. Partial coverage must be considered before interpreting results.

### Architecture

```mermaid
flowchart TD
    A[QGIS dialog and input layers] --> B[Input validation]
    B --> C[Transform polygons to raster CRS]
    C --> D[Raster windows and pixel-centre masks]
    D --> E[NumPy volume integration]
    E --> F[Individual results and union aggregate]
    F --> G[Dashboard and QC]
    F --> H[Optional spatial outputs]
    G --> I[Export snapshot]
    H --> I
    B -.-> J[Processing log]
    D -.-> J
    F -.-> J
    I -.-> J
    classDef heapBlue fill:#00568F,stroke:#00568F,color:#FFFFFF;
    class A,B,C,D,E,F,G,H,I,J heapBlue;
    linkStyle default stroke:#00568F,stroke-width:1.5px;
```

| Choice | Rationale |
|---|---|
| Python and PyQGIS | Integrate with existing map, layers, geometry operations and coordinate transforms rather than building a separate GIS application. |
| GDAL/OGR and PROJ | Read raster metadata and bounded windows, rasterize footprints and generate spatial outputs using established geospatial libraries. |
| NumPy | Vectorized masking, subtraction and mathematical operations. |
| Qt/PyQt | Native desktop interface and PDF reporting without a separate frontend or browser service. |
| Pixel-centre integration | Simple grid-based estimation without resampling the input surfaces. Requires less computation time. |
| Polygon union | Avoid duplicate sampled pixels in aggregate measurements. |
| Modular local architecture | Separate UI, numerical calculation, validation, presentation and exports for maintenance and targeted, dedicated testing. |

### Source organization

```text
HeapMetrics/
  __init__.py, plugin.py, metadata.txt, icon.png  # QGIS entry and resources
  dialog.py, theme.py                           # UI and styling
  validator.py, processor.py, volume_core.py    # validation and computation
  map_selector.py, draw_tool.py                  # interactive boundaries
  dashboard.py, units.py                         # results and display units
  visualization.py, profile.py, comparison.py   # map outputs and charts
  logger.py, export_manager.py                   # diagnostics and exports
  tests/                                        # unit and native integration tests
```

At the repository level, the documentation, benchmark scripts and test evidence have been kept separate from the installable plugin:

```text
.
├── README.md
├── ENVIRONMENT.md
├── requirements.txt
├── requirements-dev.txt
├── .gitignore
├── HeapMetrics/             # Installable plugin source and tests
├── benchmarks/              # Computational benchmark scripts
├── docs/
│   ├── images/              # Application screenshots
│   └── validation/          # Selected validation evidence
└── results/
    ├── numerical_validation/
    ├── automated_tests/
    ├── performance/
    └── sample_exports/
```

The full `Audit_Reports/` directory has been kept local. Only reviewed evidence has been copied into `results/`. See [the plugin changelog](HeapMetrics/CHANGELOG.md) for release history.

## 4. Results for the provided data

The supplied DEMs were aligned on EPSG:32644, 5757 × 3196 pixels, with approximately 0.081 m pixel spacing and pixel area 0.00656070527386 m². Both rasters were Float32 with NoData −32767. Three EPSG:4326 polygons were transformed to the supplied raster grid. No raster resampling was performed.

| Heap FID | Footprint (m²) | Valid pixels | Cut (m³) | Fill (m³) | Net (m³) |
|---|---:|---:|---:|---:|---:|
| 0 | 3831.55 | 584,045 | 16212.558253 | 0 | 16212.558253 |
| 1 | 1942.80 | 296,139 | 5928.110452 | 0 | 5928.110452 |
| 2 | 2047.25 | 312,046 | 6502.591417 | 0 | 6502.591417 |
| **Union** | **7821.60** | **1,192,230** | **28643.260122** | **0** | **28643.260122** |

Aggregate valid raster area: 7821.869649 m². Mean elevation difference: 3.661945 m, minimum: 0 m, maximum: 10.398096 m. Valid sampled coverage and aggregate extent coverage were 100% each. QC was OK. Raster-minus-vector footprint discrepancy was +0.271442 m² (0.003470%). This small discrepancy is consistent with pixel-centre approximation.

### Independent numerical validation

An independent validation was performed by using Raster Calculator and Raster Surface Volume on QGIS. The previous independent QGIS workflow produced 28643.26012150304 m³ as compared to HeapMetrics' 28643.260121503037 m³ (agreement to floating-point precision). The earlier mask comparison recorded 1,192,230 valid pixels. 

### Selection and repeatability

| Selection | FIDs | Net volume (m³) | Valid pixels |
|---|---|---:|---:|
| Single | 1 | 5928.110452 | 296,139 |
| Multiple | 0, 2 | 22715.149669 | 896,091 |
| All | 0, 1, 2 | 28643.260122 | 1,192,230 |

Exported individual results match across these selections. Ten consecutive same-session calculations were reported identical during manual testing. This is repeatability on the tested environment but not a proof of reproducibility on other systems.

### Sample analysis outputs and validation evidence

| Selection | Complete outputs | PDF report | JSON results |
|---|---|---|---|
| Single heap | [Outputs](results/sample_exports/single_heap/) | [PDF](results/sample_exports/single_heap/report.pdf) | [JSON](results/sample_exports/single_heap/summary.json) |
| Multiple heaps | [Outputs](results/sample_exports/multiple_heaps/) | [PDF](results/sample_exports/multiple_heaps/report.pdf) | [JSON](results/sample_exports/multiple_heaps/summary.json) |
| All heaps | [Outputs](results/sample_exports/all_heaps/) | [PDF](results/sample_exports/all_heaps/report.pdf) | [JSON](results/sample_exports/all_heaps/summary.json) |

Each selection includes CSV statistics, GeoTIFF, GeoPackage, JSON, HTML, PDF and a processing log.

- [Independent numerical validation](results/numerical_validation/validation_summary.md): earlier uploaded reference (QGIS raster) and plugin rasters independently compared with zero mask mismatches. 

## 5. Testing and development

From the repository root, use a separate Python 3.14 development environment with the exact packages in [requirements-dev.txt](requirements-dev.txt). Do not install them into QGIS's Python environment.

```powershell
py -3.14 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements-dev.txt
ruff format HeapMetrics --check --target-version py312
ruff check HeapMetrics --select E,F,W,I,B,UP,SIM,C4 --target-version py312
python -m compileall -q HeapMetrics
python -m unittest discover -s HeapMetrics/tests -v
```

The v0.9.1 static audit recorded 18 formatted files, zero selected Ruff violations, successful compilation and seven passing baseline tests. The expanded suite contains 84 tests (61 standalone and 23 native). Local completion was reported for the expanded tests but the consolidated 84-test log was not supplied for independent review. Native tests must execute inside QGIS, not merely be skipped in the standalone environment. See [ENVIRONMENT.md](ENVIRONMENT.md) for native execution instructions.

| Test module | Cases | Scope |
|---|---:|---|
| test_core.py | 7 | Baseline calculation, logging and exports |
| test_volume_core.py | 21 | Synthetic arrays, masks, nonfinite values and error cases |
| test_units.py | 10 | Conversion factors and labels |
| test_dashboard.py | 13 | Area statistics, formatting and QC summaries |
| test_exports.py | 10 | Export integrity, conversion and cleanup |
| test_validator.py | 13 | Native raster and input validation |
| test_spatial.py | 10 | Native masking, polygon union, CRS and difference raster |

Manual QGIS testing additionally covered installation, drawing, selection, dashboards, profiles, export formats, error recovery and lifecycle operations. Full code coverage and multi-platform testing were not pursued within the scope of this release.

See the [automated test reports](results/automated_tests/) and [baseline static audit](results/automated_tests/baseline_audit/).

## 6. Performance and scalability

The complete QGIS calculation and visualization took 0.600 s for one heap, 0.983 s for two heaps and 1.136 s for all three (1.301 s including dashboard preparation). These are individual observed runs, not repeated end-to-end averages.

A separate NumPy-only benchmark used Python 3.14.7, NumPy 2.5.5 on Windows 11 AMD64, Float32 raster inputs, a full Boolean mask, 0.01 m² cells and repeating differences +2, −1, 0, +3 m. One warm-up and five measured calls per size. Input generation and numerical checks were excluded from timing. All five workload summaries recorded PASS.

| Raster size | Pixels | Median (s) | Mean (s) | Median throughput (M pixels/s) |
|---|---:|---:|---:|---:|
| 256 × 256 | 65,536 | 0.001459 | 0.001401 | 44.92 |
| 512 × 512 | 262,144 | 0.006873 | 0.007012 | 38.14 |
| 1024 × 1024 | 1,048,576 | 0.034312 | 0.035433 | 30.56 |
| 2048 × 2048 | 4,194,304 | 0.137925 | 0.136751 | 30.41 |
| 4096 × 4096 | 16,777,216 | 0.481186 | 0.491262 | 34.87 |

Reproduce with `python -m benchmarks.benchmark_volume_core`. Raw measurements and summary are generated under `Audit_Reports/08_Performance_Benchmarking/` in the development workspace, copies are present in `results/performance/`. The observed kernel throughput is about 30–45 million pixels/s, not an end-to-end service capacity claim.

Raster-window processing avoids reading entire rasters for each small heap. However, a widely dispersed union can create a large bounding window, and NumPy temporaries and full-grid visualization increase memory and I/O requirements. For larger jobs, block-wise processing, incremental reductions and tiled output generation can be logical extensions. Peak memory and many-feature scaling have not been formally measured.

Benchmark evidence: [summary](results/performance/kernel_summary.csv), [individual runs](results/performance/kernel_runs.csv), and [environment](results/performance/benchmark_environment.txt).

## 7. Trade-offs, limitations and future work

| Current decision / limitation | Reason and next improvement |
|---|---|
| Pixel-centre rather than fractional coverage | Predictable and computationally efficient. Fractional boundary weighting could improve small or irregular heap polygon estimates and can be explored in the future release. |
| Require aligned north-up rasters | Avoid hidden resampling and grid shifts. Explicit optional alignment with documented interpolation choices can be implemented next. |
| Assume compatible vertical datums and metre elevations | Metadata alone cannot establish vertical agreement. Explicit vertical-reference checks and uncertainty reporting can be implemented in the future. |
| Synchronous processing and bounded windows | Simpler local workflow. Introduction of cancellable background tasks and block-wise integration for large processing can be explored next. |
| Full-grid optional difference output and retained run files | Preserves spatial reference and saved project usability. Adding managed output cleanup and tiled writing where useful can be implemented. |
| Single east–west profile per selected heap | Useful as a diagnostic step rather than a 3D reconstruction. Adding arbitrary transects (profiles) and optional 3D views can be useful. |
| No external basemap or cloud service | Keeps operation local and avoids external dependencies. Basemap services can be considered in the next release. |
| Tested on one QGIS/OS combination | Freeze and document the tested runtime. Expanding to compatibility checks and clean-machine installation testing needs to be implemented next. |

The processing log records validation, transformations, window and mask counts, volume statistics, QC and output events using elapsed timestamps. Logs are displayed after synchronous calculation and not as live progress. Failed spatial visualization does not discard successful numerical results. Spatial export is unavailable until visualization succeeds. Failed exports clean up incomplete output directories. There is no external monitoring service. These can be considered as some more limitations in the current release.

## 8. Other code projects

### [Tea Garden Health Analyzer](https://github.com/notgivingadam/tea-garden-health-analyzer)

**Geospatial Crop Health Analytics Platform**

Developed an interactive web application using Sentinel-2 imagery and spectral indices to assess and visualize vegetation health, water stress and soil conditions across tea plantations.

### [SkyNoid Cloud](https://github.com/notgivingadam/skynoid-cloud)

**Humanoid Robot Interaction Platform**

Developed a Python-based (FastAPI backend) web interface for remote communication, command execution and interaction with a Raspberry Pi-powered humanoid robot.

## 9. Release notes

### v1.0.0 — Initial release 

This release brings the complete heap volume analysis workflow into QGIS, from selecting heap boundaries and validating elevation data to calculating volumes and exporting reports.

- Calculate Cut, Fill and Net volumes for one or more heaps (without double counting overlapping areas).
- Explore results through the dashboard, spatial visualization, elevation profiles and comparison charts.
- Review data quality and processing logs, and export results in CSV, JSON, GeoTIFF, GeoPackage, HTML and PDF formats.

The release includes automated tests, numerical validation against QGIS, performance benchmarks and sample outputs for the provided input dataset. It has been tested on QGIS 3.44.13 on Windows 11.

To get started, install from the repository source using Method 2, or download the dedicated plugin ZIP from the [GitHub Releases page](https://github.com/notgivingadam/HeapMetrics/releases) and install it using the QGIS Plugin Manager. Current limitations and planned improvements are described in Section 7.

## 10. Contact

For questions, feedback or technical discussions about HeapMetrics, please contact [daminidsarma@gmail.com](mailto:daminidsarma@gmail.com).

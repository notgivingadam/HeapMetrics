# HeapMetrics v0.5.1
QGIS 3.44 / Qt5. Install ZIP via Plugins > Manage and Install Plugins > Install from ZIP. No pip dependencies beyond QGIS bundled GDAL and NumPy.
Select original heap DEM, base DEM, and polygon layer. Validate, then Calculate volumes. All or selected features supported. Total uses geometric union. Results are shown in the dialog; optional spatial visualization produces local GeoTIFF and GeoPackage files. Dedicated reporting and user-selected exports are planned. Pixel-centre masking, projected metre-based pixel areas, compatible vertical datums assumed. NoData and nonfinite cells excluded. Coverage is valid/sample count within raster extent; partial footprints flagged. Empty results are N/A. Processing is synchronous and uses heap bounding windows; very large windows may consume memory. Only aligned north-up rasters with default scale/offset supported. QGIS runtime testing pending.

## v0.3.0 dashboard
Overview displays union totals, height differences, footprint and valid areas, and QC. Heap details are sortable numerically and retain eight decimals for volumes. Processing log is separate. Selection changes invalidate displayed results in selected mode. Recalculate after editing input data. The processor and volume core are unchanged from v0.2.0. No exports or map-click selection in this release. QGIS runtime testing of this dashboard is pending.

## v0.4.0 map selection
Choose a polygon layer, optionally clear existing selections, then click Select heaps on map. The dialog hides and selection mode switches to selected features. Left-click inside heaps to toggle their QGIS feature selection; if polygons overlap, all hit features toggle. Right-click or Escape returns to the dialog, retaining selections. Switching to another map tool also ends selection. Calculate volumes to process the current selection. Original geometries and attributes are unchanged.

Overview and details include equal-to-base area and signed raster-minus-footprint area difference (m² and percent). This is a diagnostic, not a volume error; missing coverage may also affect it. Existing processor and volume core are unchanged. No fractional coverage or exports in this release. QGIS runtime acceptance tests required.

## v0.4.2 branding
Original supplied PNG logo used for toolbar, plugin manager, window icon and header. Dialog-local blue (#00568F) and white styling; white tables; blue volume cards with white text. Roboto is used if installed on the system; otherwise Segoe UI is requested (Qt may substitute its default). Install Roboto from the official Google Fonts website if necessary and restart QGIS. No font files are bundled. Overview scrolls on smaller displays. Error/warning colours remain distinct for QC. Calculation and map selection modules unchanged. Runtime visual testing is required.

## v0.5.1 spatial visualization
Keep Generate and load spatial visualization checked (default), then Calculate volumes. A new layer group is added to the current project on successful visualization. It contains the full-grid, polygon-masked Float32 difference GeoTIFF (DEFLATE, tiled, NoData -32767 or NaN if that sentinel would collide) and a GeoPackage of per-feature volumes. Blue outlines are ranked by net volume within the processed selection; labels show heap FID and net volume. The raster uses a symmetric red/white/blue ramp with zero in the centre. The Visualization tab shows an east–west native raster row through the maximum signed elevation difference; gaps are masked. It is one section, not a 3D model. File paths are shown in the log and Visualization tab. Each run stores its files under the current QGIS profile, HeapMetrics/visualizations/run_*. Previous groups and files are retained so saved projects can reopen them; remove unneeded groups and delete their files manually. Output geometries are 2D copies. The input layers are untouched.
Volume core is byte-identical to v0.4.2; the processor now accepts an optional visualization callback using the same valid pixels and source arrays. A visualization failure is reported without discarding successful calculation results. All plugin results table cells and headers are centred. Coverage text is white; the unfilled track uses dark blue-grey for contrast. Native QGIS attribute table alignment is controlled by QGIS, not this plugin. 3D view integration, arbitrary transects, user-directed exports and reports remain future work. GUI and GDAL/QGIS runtime testing is required.

## v0.6.0 exports
Calculate, open Exports, select formats and choose an existing folder. A unique run directory is created. CSV separates individual heaps and union aggregate; JSON includes full statistics and provenance. Spatial files are copied from successful visualization, not recalculated. HTML/PDF reports include the logo, volumes, QC and assumptions. PDF uses Qt printing. Recalculate after editing input data.

### v0.6.1: Actual-range raster legend
New difference layers use exact minimum and maximum of valid written Float32 pixels, not a symmetric artificial range. Cut-only and fill-only data use sequential ramps; mixed data use a diverging ramp with zero neutral. Constant data use one exact-value color. NoData is excluded. Existing layers must be regenerated to apply the new style.

## v0.8.0
Based on v0.6.1, not the experimental fractional release. Browse local DEMs or polygon files, or choose loaded layers. GeoPackage polygon tables can be selected. Double-click a heap result to zoom. Choose an individual profile; comparison charts show signed net and positive fill magnitudes. Reports include available chart and map snapshots. Processing time includes calculation and map layer generation, excluding report image rendering. Fractional coverage is future scope. QGIS runtime testing is required.

## v0.8.1 refinements
- Draw polygons with left-click, Backspace undo, right-click finish, Esc cancel. Draw again to append; save the temporary layer as a GeoPackage before closing the project.
- Units affect display, CSV and reports. JSON, source GeoTIFF and GeoPackage numeric attributes remain SI; current map labels use display units.
- Overview and Quality Control separate user-facing metrics and technical diagnostics. Coverage inside the raster and vector extent coverage are distinct.
- Vertical comparison charts, bold totals, profile transect map layer, four-line labels and bold log headings.
- Fractional coverage remains future scope. QGIS runtime acceptance testing required.

## v0.8.2 layout refinement
Selection controls share one row. Drawing and saving controls share a second compact row. Tabs use consistent bold fonts, wider padding, no text elision, and overflow scroll buttons. Calculation and export modules are unchanged.

## v0.8.3 layout refinement
- Removed minimum and maximum elevation difference from Overview only; retained in analysis, per-heap results and exports.
- Content-aware tab widths with scroll buttons; resizable top-level window with a size grip and scrollable content.
- No changes to calculation or export algorithms.

## v0.8.6 UI refinement
White tab strip, wheel navigation disabled on tabs, three schematic aggregate indicators, QC-only columns removed from Heap Details, and updated Browse and analyzer labels. Technical statistics remain in QC and exports.

### v0.8.6
Title-case button and tab captions; main actions ordered Help / About, Validate Inputs, Calculate Volumes, Units, Close. No computational changes.

### v0.8.6
Removed the redundant footer methodology note and Help/About button. Smoothed dashboard schematic graphics. Map selection now uses canvas-to-layer coordinates, direct memory-layer feature hit testing, refreshed extents, and a visible selection overlay. Runtime verification in QGIS is required.

## v0.8.7
Removed redundant overlap/methodology statements from the processing log. QC footprint differences use six decimal places. Elevation profiles and transects are individual-only and remain blank until a heap is explicitly selected in the Visualization dropdown. HTML/PDF reports include only the currently selected individual profile, if available. Aggregate volumes, comparison charts, difference raster and spatial exports remain available for the analyzed footprint.

## v0.9.0
Restored the basemap-free v0.8.7 baseline. Export directories use local export date and time: `HeapMetrics_YYYY-MM-DD_HH-MM-SS`. Same-second collisions receive a numeric suffix. Previously added map layers are not automatically removed from existing projects.

## Detailed processing history (0.9.0)

Processing events are recorded with elapsed monotonic timestamps, including input checks, coordinate transformations, raster windows, mask counts, individual and aggregate measurements, QC and spatial output generation. Copy Log, Save Log and Clear Log operate on the visible log; clearing it does not discard analysis provenance in exports. Each export creates `processing_log.txt` with analysis history and current export events. JSON and reports contain the history available when each file is written. Logs are displayed after synchronous processing finishes; they are not a live progress indicator. All log measurements use SI units. No basemap or fractional coverage is included.

Run pure Python regression tests from the folder containing HeapMetrics: `python -m unittest discover -s HeapMetrics/tests -v`. QGIS integration, PDF rendering and performance measurements must be verified in QGIS itself. See test_results.txt for the checks run during packaging.

# Independent numerical validation

## Scope

Earlier supplied HeapMetrics `difference.tif` and QGIS Raster Calculator reference `difference_qgis.tif` were independently compared using Rasterio and NumPy. The reference raster was generated in the earlier QGIS workflow; this check does not independently reconstruct the reference from the original DEMs. These are earlier validation artifacts, not the newly exported November 28 release files.

## Method and results

Both rasters have identical CRS (EPSG:32644), dimensions (5757 × 3196), and affine transforms. Pixel area is 0.006560705273863706 m². Validity is defined by the raster mask and finite elevation differences; the different NoData encodings (NaN and −32767) are handled separately. Residuals and volume sums use float64 arithmetic.

| Metric | HeapMetrics | QGIS reference |
|---|---:|---:|
| Valid pixels | 1,192,230 | 1,192,230 |
| Cut (m³) | 28643.260121503037 | 28643.260121503037 |
| Fill (m³) | 0 | 0 |
| Net (m³) | 28643.260121503037 | 28643.260121503037 |

| Comparison | Result |
|---|---:|
| Validity-mask mismatches | 0 |
| Residual MAE (m) | 0 |
| Residual RMSE (m) | 0 |
| Maximum absolute residual (m) | 0 |

The recomputed volumes also match the earlier supplied HeapMetrics aggregate CSV. The previously reported QGIS Raster Surface Volume value was 28643.26012150304 m³ (rounding difference only); the original tool report was not available for this check.

## Interpretation

The two stored difference rasters agree exactly on valid pixel values and masks. This confirms numerical consistency with the supplied QGIS reference, not independent survey accuracy or the accuracy of the base DEM. Fractional pixel coverage, vertical datum errors and DEM uncertainty are outside this comparison.

## Repeatability and sample outputs

The separate [repeated-run results](repeated_run_results.csv) and [reproducibility summary](reproducibility_summary.txt) are generated from ten local aggregate CSV exports. Consult those reports for the actual matching count; this raster comparison did not inspect those ten runs.

See [sample exports](../sample_exports/) for the final selection scenarios. The raw reference raster is not required in the public repository; retain it locally unless redistribution is permitted.

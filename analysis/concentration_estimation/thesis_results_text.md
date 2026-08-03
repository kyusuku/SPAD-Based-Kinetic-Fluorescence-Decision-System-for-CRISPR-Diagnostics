# Suggested Thesis Text

## Methods

Descriptive concentration-estimation performance was examined at 30 reference
levels from 0 to 290 ug/mL in 10 ug/mL increments. One real-time user-interface
run was recorded per level; acquisition durations ranged from 120 to 130 seconds.
The displayed interval midpoint was treated as the point estimate, and
signed deviation was defined as the midpoint estimate minus the reference
concentration. The displayed lower and upper values were retained as UI
sequential-estimation intervals. They were not treated as replicate-based
confidence intervals.

## Results

Across the 30 concentration levels, the mean signed deviation was
5.95 ug/mL, indicating an average positive offset. The
MAE was 11.49 ug/mL and the RMSE was
13.00 ug/mL. The largest absolute deviation was
20.82 ug/mL at a reference concentration
of 40 ug/mL. MAPE across
the 29 nonzero levels was 18.82%; the
water condition was excluded because percentage error is undefined at zero.
The midpoint estimates were strongly associated with the reference series
(OLS slope 0.924, intercept
17.01 ug/mL, R-squared
0.9861), although association alone does not demonstrate
analytical accuracy. The reference value fell within the displayed UI interval
for 7 of 30
measurements (23.3%).

## Figure Caption

Concentration-estimation performance of the real-time SPAD dashboard over the
0-290 ug/mL reference range. (a) UI midpoint estimate versus reference
concentration; vertical bars show the displayed UI sequential-estimation
intervals, and the dashed line denotes ideal identity. (b) Signed estimation
deviation, calculated as midpoint estimate minus reference concentration. Each
reference level was measured once, with acquisition durations of 120 to 130 seconds.

## Limitations

These results provide a descriptive system-level estimation assessment rather
than a complete analytical-performance validation. There was one run per
concentration, so between-run repeatability and preparation-to-preparation
variation were not estimated. Acquisition durations were not identical, and
individual-run calibration provenance was unavailable. In addition, the UI
intervals arise from a sequential streaming calculation conditional on fixed
calibration coefficients; they are not independent replicate intervals and do
not include calibration-coefficient uncertainty. Replicated independently
prepared samples collected for a fixed duration are required before making
accuracy, precision, or repeatability claims.

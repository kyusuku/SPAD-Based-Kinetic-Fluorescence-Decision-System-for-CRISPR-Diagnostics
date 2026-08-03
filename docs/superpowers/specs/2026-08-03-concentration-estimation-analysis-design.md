# Concentration-Estimation Analysis Design

## Goal

Convert the 30 real-time UI measurements supplied by the user into reproducible,
thesis-ready quantitative artifacts: a row-level CSV, a summary CSV, a two-panel
figure in raster and vector formats, and concise suggested thesis wording.

The analysis describes concentration-estimation performance. It does not claim
analytical accuracy, repeatability, independent validation, or clinical
diagnostic performance.

## Experimental Scope and Interpretation

- The reference concentrations are 0 through 290 ug/mL in 10 ug/mL increments.
- There is one UI run per reference concentration.
- Run durations range from 120 to 130 seconds and are not identical.
- The 0 ug/mL condition is a water sample.
- The calibration provenance is mixed: some measurements may have contributed
  to calibration and others may not have. Because the individual provenance is
  unavailable, all 30 measurements are analyzed together as a descriptive data
  set, not an independent validation set.
- The UI midpoint is the concentration estimate used to calculate deviation.
- The supplied lower and upper bounds are displayed as UI sequential-estimation
  intervals. They quantify within-run streaming uncertainty under the dashboard's
  current calculation; they are not replicate-based confidence intervals and do
  not include calibration-coefficient uncertainty.
- Unequal durations are retained and reported. Without timestamped raw data, the
  runs cannot be retrospectively truncated to a common endpoint.

## Derived Row-Level Values

For reference concentration `C` and UI midpoint estimate `C_hat`, calculate:

```text
signed_deviation_ug_ml = C_hat - C
absolute_deviation_ug_ml = abs(C_hat - C)
relative_deviation_percent = 100 * (C_hat - C) / C
absolute_relative_error_percent = 100 * abs(C_hat - C) / C
interval_contains_reference = lower_bound <= C <= upper_bound
```

Relative values are undefined at 0 ug/mL and must be stored as empty CSV fields,
not zero or infinity. Run durations are stored both as the supplied `M:SS` text
and as integer seconds.

The primary CSV, `concentration_estimation_results.csv`, contains:

1. `sample_label`
2. `reference_concentration_ug_ml`
3. `duration_text`
4. `duration_seconds`
5. `lower_bound_ug_ml`
6. `midpoint_estimate_ug_ml`
7. `upper_bound_ug_ml`
8. `signed_deviation_ug_ml`
9. `absolute_deviation_ug_ml`
10. `relative_deviation_percent`
11. `absolute_relative_error_percent`
12. `interval_contains_reference`

Numeric values derived from the supplied two-decimal UI values are written with
stable decimal formatting suitable for direct inspection and reuse.

## Summary Metrics

The summary CSV, `concentration_estimation_summary.csv`, contains one metric per
row with its value, unit, sample count, and interpretation. Calculate:

- sample count (`n = 30`);
- mean signed deviation (bias), in ug/mL;
- mean absolute error (MAE), in ug/mL;
- root mean squared error (RMSE), in ug/mL;
- maximum absolute deviation, in ug/mL, with its reference concentration;
- mean absolute percentage error (MAPE), excluding 0 ug/mL;
- ordinary least-squares slope, intercept, and R-squared for midpoint estimate
  versus reference concentration;
- number and percentage of reference concentrations contained in the supplied
  UI intervals; and
- minimum, maximum, and mean acquisition duration.

R-squared is reported only as association/linearity information and must not be
described as accuracy. The summary must state that metrics pool one run at each
concentration and therefore do not estimate repeatability.

## Figure Design

Create one two-panel figure named `concentration_estimation_performance` in PDF
and 300-dpi PNG formats.

### Panel A: Estimated Versus Reference Concentration

- x-axis: `Reference concentration (ug/mL)`;
- y-axis: `UI midpoint estimate (ug/mL)`;
- plot the midpoint at each of the 30 reference concentrations;
- use asymmetric vertical error bars from the supplied lower and upper bounds;
- add a dashed `y = x` identity line;
- distinguish the water sample without implying that it is a concentration
  replicate; and
- use colorblind-safe colors, legible markers, and print-compatible line widths.

### Panel B: Estimation Deviation

- x-axis: `Reference concentration (ug/mL)`;
- y-axis: `Deviation, estimate - reference (ug/mL)`;
- plot all 30 signed deviations;
- add a horizontal zero-deviation reference line; and
- do not add pass/fail shading because no analytical acceptance tolerance was
  predefined.

The figure caption must call the intervals `displayed UI sequential-estimation
intervals`, not 95% confidence intervals. It must state that each concentration
has one run and durations range from 120 to 130 seconds.

## Thesis-Ready Text

Create `thesis_results_text.md` containing:

- a short methods paragraph defining the reference levels, one-run design,
  durations, midpoint estimate, interval meaning, and deviation formula;
- a results paragraph populated from the generated summary metrics;
- a figure caption; and
- a limitations paragraph covering the lack of replicate runs, unequal
  durations, mixed calibration provenance, sequential interval semantics, and
  omitted calibration-coefficient uncertainty.

The wording must use `estimation performance`, `deviation`, or `observed error`.
It must not use `validated accuracy`, `precision`, `repeatability`, or
`independent validation` as claims.

## Reproducible Implementation

Add `scripts/analyze_concentration_estimation.py` as the single calculation and
plotting entry point. It embeds the exact supplied measurements as an immutable
input table, validates them, computes the derived values and summary metrics,
and regenerates every output in `analysis/concentration_estimation/`.

The script may use Python's standard library plus NumPy and Matplotlib already
available in the analysis environment. It must fail with a clear message if a
required dependency is missing rather than silently producing partial output.

## Validation and Error Handling

Before writing outputs, verify:

- exactly 30 rows exist;
- reference concentrations are unique and equal to 0, 10, ..., 290 ug/mL;
- each duration parses correctly and lies between 120 and 130 seconds;
- all bounds and midpoint values are finite;
- every row satisfies `lower_bound <= midpoint <= upper_bound`;
- the midpoint agrees with `(lower_bound + upper_bound) / 2` within 0.01 ug/mL,
  allowing for two-decimal UI rounding; and
- no relative percentage is calculated for the water row.

After generation, verify:

- the row-level CSV has 30 data rows and the required columns;
- summary metrics recompute from the row-level CSV within numerical tolerance;
- both PNG and PDF exist and are non-empty;
- the PNG renders without clipped labels, overlapping panels, or unreadable
  annotation; and
- the thesis text uses the generated values and the approved conservative
  scientific framing.

## Output Paths

```text
scripts/analyze_concentration_estimation.py
analysis/concentration_estimation/concentration_estimation_results.csv
analysis/concentration_estimation/concentration_estimation_summary.csv
analysis/concentration_estimation/concentration_estimation_performance.png
analysis/concentration_estimation/concentration_estimation_performance.pdf
analysis/concentration_estimation/thesis_results_text.md
```

## Acceptance Criteria

1. All 30 supplied measurements are represented exactly and durations are
   converted correctly.
2. Deviations and summary metrics are reproducible from the committed script.
3. The zero-concentration row has no relative-error value.
4. The plot provides both agreement-to-identity and signed-deviation views.
5. PDF and 300-dpi PNG outputs are suitable for thesis insertion.
6. No artifact misrepresents the data as replicated, wholly independent, or a
   complete analytical-accuracy validation.

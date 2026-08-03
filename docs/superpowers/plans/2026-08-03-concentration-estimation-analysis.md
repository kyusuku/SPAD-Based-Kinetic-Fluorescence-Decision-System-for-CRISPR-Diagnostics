# Concentration-Estimation Analysis Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Generate reproducible CSV metrics, a thesis-quality two-panel PDF/PNG figure, and conservative thesis-ready text from the 30 supplied real-time concentration estimates.

**Architecture:** A single Python module owns the immutable measurements, validation, row derivation, summary statistics, CSV serialization, figure generation, and thesis-text rendering. Standard-library code performs the calculations; Matplotlib is imported only by the plot writer. A `unittest` module verifies the numerical contract and complete artifact bundle.

**Tech Stack:** Python 3.11+, Python standard library, Matplotlib 3.8–3.x, `unittest`, CSV, PDF, and PNG.

---

## File Map

- Create `scripts/__init__.py` so tests can import the generator.
- Create `scripts/analyze_concentration_estimation.py` for data, calculations, writers, plotting, and CLI execution.
- Create `tests/test_analyze_concentration_estimation.py` for numerical and artifact regression tests.
- Generate five outputs under `analysis/concentration_estimation/`: row-level CSV, summary CSV, PNG, PDF, and thesis text.

### Task 1: Define the numerical contract with failing tests

**Files:**
- Create: `scripts/__init__.py`
- Create: `tests/test_analyze_concentration_estimation.py`

- [ ] **Step 1: Create an empty package marker**

Create an empty `scripts/__init__.py`.

- [ ] **Step 2: Write the calculation tests**

Create `tests/test_analyze_concentration_estimation.py` with imports from
`scripts.analyze_concentration_estimation` and these exact assertions:

```python
class ConcentrationEstimationCalculationTests(unittest.TestCase):
    def test_duration_parser(self):
        self.assertEqual(parse_duration_seconds("2:00"), 120)
        self.assertEqual(parse_duration_seconds("2:10"), 130)
        with self.assertRaisesRegex(ValueError, "M:SS"):
            parse_duration_seconds("120")

    def test_derived_rows(self):
        validate_measurements(RAW_MEASUREMENTS)
        rows = derive_measurements(RAW_MEASUREMENTS)
        self.assertEqual(len(rows), 30)
        self.assertEqual(
            [row.reference_concentration_ug_ml for row in rows],
            list(range(0, 300, 10)),
        )
        self.assertEqual(rows[0].sample_label, "water")
        self.assertEqual(rows[0].duration_seconds, 127)
        self.assertAlmostEqual(rows[0].signed_deviation_ug_ml, 18.03)
        self.assertIsNone(rows[0].relative_deviation_percent)
        self.assertFalse(rows[0].interval_contains_reference)
        self.assertAlmostEqual(rows[4].signed_deviation_ug_ml, 20.82)
        self.assertAlmostEqual(rows[4].absolute_relative_error_percent, 52.05)

    def test_summary_metrics(self):
        summary = summarize_measurements(derive_measurements(RAW_MEASUREMENTS))
        expected = {
            "sample_count": 30,
            "bias_ug_ml": 5.954666666666665,
            "mae_ug_ml": 11.485333333333333,
            "rmse_ug_ml": 13.004366446185166,
            "max_absolute_deviation_ug_ml": 20.82,
            "max_absolute_deviation_reference_ug_ml": 40.0,
            "mape_percent_excluding_zero": 18.816482372728398,
            "ols_slope": 0.9237468298109011,
            "ols_intercept_ug_ml": 17.01137634408599,
            "r_squared": 0.9861024689898896,
            "interval_inclusion_count": 7,
            "interval_inclusion_percent": 23.333333333333332,
            "duration_min_seconds": 120,
            "duration_max_seconds": 130,
            "duration_mean_seconds": 122.16666666666667,
        }
        for key, value in expected.items():
            if isinstance(value, int):
                self.assertEqual(summary[key], value)
            else:
                self.assertAlmostEqual(summary[key], value, places=12)
```

The test file must import `unittest` and the five named functions/constants, and
must end with `unittest.main()` under the normal `__main__` guard.

- [ ] **Step 3: Verify the missing implementation fails**

Run:

```bash
python3 -m unittest tests/test_analyze_concentration_estimation.py -v
```

Expected: FAIL with `ModuleNotFoundError` for
`scripts.analyze_concentration_estimation`.

- [ ] **Step 4: Commit the failing tests**

```bash
git add scripts/__init__.py tests/test_analyze_concentration_estimation.py
git commit -m "test: define concentration estimation analysis contract"
```

### Task 2: Implement validated derivation and summary statistics

**Files:**
- Create: `scripts/analyze_concentration_estimation.py`
- Test: `tests/test_analyze_concentration_estimation.py`

- [ ] **Step 1: Add immutable typed measurements**

Define frozen `RawMeasurement` and `DerivedMeasurement` dataclasses. Populate
the immutable input tuple exactly as follows:

```python
RAW_MEASUREMENTS = (
    RawMeasurement("water", 0, "2:07", 13.38, 18.03, 22.69),
    RawMeasurement("", 10, "2:02", 23.09, 27.65, 32.22),
    RawMeasurement("", 20, "2:00", 28.34, 31.70, 35.07),
    RawMeasurement("", 30, "2:08", 36.12, 40.03, 43.93),
    RawMeasurement("", 40, "2:04", 56.77, 60.82, 64.87),
    RawMeasurement("", 50, "2:00", 63.43, 67.46, 71.49),
    RawMeasurement("", 60, "2:02", 69.35, 73.34, 77.32),
    RawMeasurement("", 70, "2:00", 83.88, 88.05, 92.23),
    RawMeasurement("", 80, "2:08", 71.78, 76.33, 80.88),
    RawMeasurement("", 90, "2:00", 104.49, 108.81, 113.14),
    RawMeasurement("", 100, "2:00", 77.39, 81.38, 85.37),
    RawMeasurement("", 110, "2:06", 120.61, 125.51, 130.42),
    RawMeasurement("", 120, "2:01", 111.45, 116.56, 121.66),
    RawMeasurement("", 130, "2:10", 138.18, 142.47, 146.76),
    RawMeasurement("", 140, "2:00", 149.49, 154.40, 159.32),
    RawMeasurement("", 150, "2:01", 158.17, 162.91, 167.64),
    RawMeasurement("", 160, "2:00", 168.32, 173.75, 179.18),
    RawMeasurement("", 170, "2:01", 165.56, 170.87, 176.17),
    RawMeasurement("", 180, "2:01", 171.73, 177.39, 183.05),
    RawMeasurement("", 190, "2:00", 195.03, 199.58, 204.14),
    RawMeasurement("", 200, "2:00", 185.19, 196.01, 206.83),
    RawMeasurement("", 210, "2:00", 200.14, 204.43, 208.71),
    RawMeasurement("", 220, "2:00", 228.39, 233.15, 237.92),
    RawMeasurement("", 230, "2:02", 233.03, 238.17, 243.31),
    RawMeasurement("", 240, "2:01", 248.04, 254.90, 261.76),
    RawMeasurement("", 250, "2:03", 232.61, 237.69, 242.78),
    RawMeasurement("", 260, "2:01", 244.66, 248.37, 252.08),
    RawMeasurement("", 270, "2:00", 264.77, 269.03, 273.30),
    RawMeasurement("", 280, "2:01", 273.40, 279.24, 285.08),
    RawMeasurement("", 290, "2:06", 266.27, 270.61, 274.96),
)
```

- [ ] **Step 2: Implement parsing and validation**

Implement `parse_duration_seconds()` and `validate_measurements()` with these
contracts:

```python
def parse_duration_seconds(value: str) -> int:
    parts = value.split(":")
    if len(parts) != 2 or not all(part.isdigit() for part in parts):
        raise ValueError(f"Duration must use M:SS format: {value!r}")
    minutes, seconds = (int(part) for part in parts)
    if seconds >= 60:
        raise ValueError(f"Duration must use M:SS format: {value!r}")
    return minutes * 60 + seconds


def validate_measurements(measurements):
    if len(measurements) != 30:
        raise ValueError("Expected exactly 30 measurements")
    references = [row.reference_concentration_ug_ml for row in measurements]
    if references != [float(value) for value in range(0, 300, 10)]:
        raise ValueError("Reference concentrations must equal 0, 10, ..., 290")
    for row in measurements:
        duration = parse_duration_seconds(row.duration_text)
        values = (row.reference_concentration_ug_ml, row.lower_bound_ug_ml,
                  row.midpoint_estimate_ug_ml, row.upper_bound_ug_ml)
        if not 120 <= duration <= 130:
            raise ValueError("Duration must be between 120 and 130 seconds")
        if not all(math.isfinite(value) for value in values):
            raise ValueError("All values must be finite")
        if not row.lower_bound_ug_ml <= row.midpoint_estimate_ug_ml <= row.upper_bound_ug_ml:
            raise ValueError("Each row must satisfy lower <= midpoint <= upper")
        displayed_midpoint = (row.lower_bound_ug_ml + row.upper_bound_ug_ml) / 2
        if not math.isclose(row.midpoint_estimate_ug_ml, displayed_midpoint, abs_tol=0.011):
            raise ValueError("Midpoint does not match bounds within UI rounding")
```

- [ ] **Step 3: Implement row derivation and summary**

`derive_measurements()` must compute midpoint-minus-reference deviation, leave
both percentage fields as `None` for water, and use inclusive interval
containment. `summarize_measurements()` must calculate the test values using
`statistics.fmean`, the RMSE definition, and ordinary least squares:

```python
slope = sum((x - x_mean) * (y - y_mean) for x, y in zip(xs, ys, strict=True)) \
    / sum((x - x_mean) ** 2 for x in xs)
intercept = y_mean - slope * x_mean
r_squared = 1 - sum((y - (slope * x + intercept)) ** 2 for x, y in zip(xs, ys, strict=True)) \
    / sum((y - y_mean) ** 2 for y in ys)
```

- [ ] **Step 4: Run the numerical contract**

```bash
python3 -m unittest tests/test_analyze_concentration_estimation.py -v
python3 -m py_compile scripts/analyze_concentration_estimation.py
git diff --check
```

Expected: all calculation tests PASS; syntax and whitespace checks exit 0.

- [ ] **Step 5: Commit the calculation layer**

```bash
git add scripts/analyze_concentration_estimation.py
git commit -m "feat: calculate concentration estimation deviations"
```

### Task 3: Define the output-bundle contract

**Files:**
- Modify: `tests/test_analyze_concentration_estimation.py`

- [ ] **Step 1: Add a failing end-to-end test**

Import `csv`, `tempfile`, `Path`, and `generate_outputs`, then add:

```python
class ConcentrationEstimationArtifactTests(unittest.TestCase):
    def test_complete_bundle(self):
        with tempfile.TemporaryDirectory() as temp_directory:
            output_directory = Path(temp_directory)
            generate_outputs(output_directory)
            expected = {
                "concentration_estimation_results.csv",
                "concentration_estimation_summary.csv",
                "concentration_estimation_performance.png",
                "concentration_estimation_performance.pdf",
                "thesis_results_text.md",
            }
            self.assertEqual({path.name for path in output_directory.iterdir()}, expected)

            with (output_directory / "concentration_estimation_results.csv").open(
                encoding="utf-8", newline=""
            ) as handle:
                rows = list(csv.DictReader(handle))
            self.assertEqual(len(rows), 30)
            self.assertEqual(rows[0]["sample_label"], "water")
            self.assertEqual(rows[0]["duration_seconds"], "127")
            self.assertEqual(rows[0]["relative_deviation_percent"], "")
            self.assertEqual(rows[4]["signed_deviation_ug_ml"], "20.82")

            with (output_directory / "concentration_estimation_summary.csv").open(
                encoding="utf-8", newline=""
            ) as handle:
                summary = {row["metric"]: row for row in csv.DictReader(handle)}
            self.assertEqual(summary["sample_count"]["value"], "30")
            self.assertEqual(summary["mae_ug_ml"]["value"], "11.4853")
            self.assertEqual(summary["interval_inclusion_count"]["value"], "7")

            png = (output_directory / "concentration_estimation_performance.png").read_bytes()
            pdf = (output_directory / "concentration_estimation_performance.pdf").read_bytes()
            self.assertTrue(png.startswith(b"\x89PNG\r\n\x1a\n"))
            self.assertTrue(pdf.startswith(b"%PDF"))

            thesis_text = (output_directory / "thesis_results_text.md").read_text()
            self.assertIn("MAE was 11.49 ug/mL", thesis_text)
            self.assertIn("7 of 30", thesis_text)
            self.assertIn("120 to 130 seconds", thesis_text)
            self.assertNotIn("validated accuracy", thesis_text.lower())
```

- [ ] **Step 2: Verify the output test fails**

```bash
python3 -m unittest tests/test_analyze_concentration_estimation.py -v
```

Expected: FAIL because `generate_outputs` is missing.

- [ ] **Step 3: Commit the failing output contract**

```bash
git add tests/test_analyze_concentration_estimation.py
git commit -m "test: define concentration estimation artifact bundle"
```

### Task 4: Implement CSV, plot, and thesis-text writers

**Files:**
- Modify: `scripts/analyze_concentration_estimation.py`
- Test: `tests/test_analyze_concentration_estimation.py`

- [ ] **Step 1: Implement stable CSV serialization**

Use `csv.DictWriter` with these exact result columns:

```python
RESULT_FIELDS = (
    "sample_label", "reference_concentration_ug_ml", "duration_text",
    "duration_seconds", "lower_bound_ug_ml", "midpoint_estimate_ug_ml",
    "upper_bound_ug_ml", "signed_deviation_ug_ml",
    "absolute_deviation_ug_ml", "relative_deviation_percent",
    "absolute_relative_error_percent", "interval_contains_reference",
)
```

Write supplied concentration values and deviations with two decimals,
percentages with four decimals, booleans as lowercase `true`/`false`, and `None`
as an empty field. Write the summary as one row per metric with columns
`metric,value,unit,sample_count,interpretation`; use four decimals for aggregate
floating-point values.

- [ ] **Step 2: Implement the two-panel figure**

Implement `write_performance_figure(png_path, pdf_path, rows)` using Matplotlib:

```python
figure, (agreement_axis, deviation_axis) = plt.subplots(
    2, 1, figsize=(7.2, 8.2), constrained_layout=True
)
agreement_axis.plot([0, 300], [0, 300], "--", color="#4D4D4D",
                    label="Identity (estimate = reference)")
agreement_axis.errorbar(
    references[1:], estimates[1:], yerr=(lower_errors[1:], upper_errors[1:]),
    fmt="o", color="#0072B2", ecolor="#56B4E9", capsize=2.5,
    label="UI midpoint and displayed interval",
)
agreement_axis.errorbar(
    references[0], estimates[0], yerr=([lower_errors[0]], [upper_errors[0]]),
    fmt="s", color="#D55E00", ecolor="#E69F00", capsize=2.5,
    label="Water (0 ug/mL)",
)
agreement_axis.set(xlim=(-5, 300), ylim=(-5, 300),
                   xlabel="Reference concentration (ug/mL)",
                   ylabel="UI midpoint estimate (ug/mL)")
agreement_axis.legend(loc="lower right", fontsize=8.5)

deviation_axis.scatter(references, deviations, c=colors, s=27,
                       edgecolors="white", linewidths=0.4)
deviation_axis.axhline(0, linestyle="--", color="#4D4D4D")
deviation_axis.set(xlim=(-5, 300),
                   xlabel="Reference concentration (ug/mL)",
                   ylabel="Deviation, estimate - reference (ug/mL)")
figure.savefig(png_path, dpi=300, facecolor="white")
figure.savefig(pdf_path, facecolor="white")
plt.close(figure)
```

Add `(a)` and `(b)` panel labels and light gray grids. Import Matplotlib inside
the writer and raise a clear `RuntimeError` if it is unavailable.

- [ ] **Step 3: Implement conservative thesis text**

`build_thesis_text(summary)` must generate Methods, Results, Figure Caption,
and Limitations sections. Populate bias `5.95 ug/mL`, MAE `11.49 ug/mL`, RMSE
`13.00 ug/mL`, maximum deviation `20.82 ug/mL at 40 ug/mL`, MAPE `18.82%`
excluding water, OLS slope `0.924`, intercept `17.01 ug/mL`, R-squared `0.9861`,
and interval inclusion `7 of 30 (23.3%)`. State that there was one run per
level, durations were 120–130 seconds, provenance was mixed, and displayed
intervals omit calibration-coefficient uncertainty. Do not claim validated
accuracy, precision, repeatability, or independent validation.

- [ ] **Step 4: Implement dependency preflight and orchestration**

Before creating the output directory, `generate_outputs(output_directory)` must
verify that Matplotlib imports successfully. It must then derive rows, summarize
them, create the directory, and write exactly the five specified outputs. Add a
CLI defaulting `--output-directory` to `analysis/concentration_estimation` and
print the completed path.

- [ ] **Step 5: Create an isolated plotting environment**

```bash
python3 -m venv /tmp/spad-estimation-venv
/tmp/spad-estimation-venv/bin/python -m pip install 'matplotlib>=3.8,<4'
```

Expected: Matplotlib installs in the temporary environment. If the download is
blocked, rerun the install with network approval; do not create partial outputs.

- [ ] **Step 6: Run tests and commit the generator**

```bash
/tmp/spad-estimation-venv/bin/python -m unittest tests/test_analyze_concentration_estimation.py -v
python3 -m py_compile scripts/analyze_concentration_estimation.py
git diff --check
git add scripts/analyze_concentration_estimation.py tests/test_analyze_concentration_estimation.py
git commit -m "feat: generate concentration estimation thesis artifacts"
```

Expected: all tests PASS and both checks exit 0 before the commit.

### Task 5: Generate and visually verify the final artifacts

**Files:**
- Create: `analysis/concentration_estimation/concentration_estimation_results.csv`
- Create: `analysis/concentration_estimation/concentration_estimation_summary.csv`
- Create: `analysis/concentration_estimation/concentration_estimation_performance.png`
- Create: `analysis/concentration_estimation/concentration_estimation_performance.pdf`
- Create: `analysis/concentration_estimation/thesis_results_text.md`

- [ ] **Step 1: Generate the output bundle**

```bash
/tmp/spad-estimation-venv/bin/python scripts/analyze_concentration_estimation.py
```

Expected: the script reports the output directory and writes five files.

- [ ] **Step 2: Verify files and numerical contracts**

```bash
/tmp/spad-estimation-venv/bin/python -m unittest tests/test_analyze_concentration_estimation.py -v
wc -l analysis/concentration_estimation/concentration_estimation_results.csv
file analysis/concentration_estimation/concentration_estimation_performance.png analysis/concentration_estimation/concentration_estimation_performance.pdf
```

Expected: all tests PASS; the results CSV has 31 lines; `file` identifies PNG
and PDF outputs.

- [ ] **Step 3: Inspect the PNG visually**

Use the image-viewing tool to confirm both panels, panel labels, axes, legends,
error bars, identity line, zero line, and distinct water marker are visible and
not clipped. If needed, adjust only layout/font/legend settings, regenerate both
formats, and rerun the tests.

- [ ] **Step 4: Commit only the generated artifacts**

```bash
git add analysis/concentration_estimation/concentration_estimation_results.csv analysis/concentration_estimation/concentration_estimation_summary.csv analysis/concentration_estimation/concentration_estimation_performance.png analysis/concentration_estimation/concentration_estimation_performance.pdf analysis/concentration_estimation/thesis_results_text.md
git commit -m "docs: add concentration estimation thesis results"
```

- [ ] **Step 5: Run final committed-state verification**

```bash
/tmp/spad-estimation-venv/bin/python -m unittest tests/test_analyze_concentration_estimation.py -v
git status --short
git log -5 --oneline
```

Expected: all tests PASS, the worktree is clean, and the analysis commits appear
in the log.

# Separated Concentration Plots Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add standalone estimated-versus-reference and signed-deviation figures in 300-dpi PNG and vector PDF formats while preserving the existing combined figure and calculations.

**Architecture:** Extract the two existing axes renderers into shared helpers. Reuse those helpers for both the combined figure and two new single-axes figures so styling and data semantics cannot drift.

**Tech Stack:** Python 3.14, Matplotlib 3.11, `unittest`, PNG, PDF.

---

### Task 1: Extend the artifact contract

**Files:**
- Modify: `tests/test_analyze_concentration_estimation.py`

- [ ] **Step 1: Require the four standalone files**

Add these names to the existing `expected` set:

```python
"concentration_estimate_vs_reference.png",
"concentration_estimate_vs_reference.pdf",
"concentration_deviation.png",
"concentration_deviation.pdf",
```

Replace the two-file signature assertions with loops covering all three PNGs
and all three PDFs:

```python
for filename in (
    "concentration_estimation_performance.png",
    "concentration_estimate_vs_reference.png",
    "concentration_deviation.png",
):
    self.assertTrue((output_directory / filename).read_bytes().startswith(
        b"\x89PNG\r\n\x1a\n"
    ))

for filename in (
    "concentration_estimation_performance.pdf",
    "concentration_estimate_vs_reference.pdf",
    "concentration_deviation.pdf",
):
    self.assertTrue((output_directory / filename).read_bytes().startswith(b"%PDF"))
```

- [ ] **Step 2: Verify RED**

Run:

```bash
PYTHONDONTWRITEBYTECODE=1 MPLCONFIGDIR=/tmp/spad-mpl-cache XDG_CACHE_HOME=/tmp/spad-xdg-cache /tmp/spad-estimation-venv/bin/python -m unittest tests/test_analyze_concentration_estimation.py -v
```

Expected: the artifact test FAILS because the four standalone files are absent.

- [ ] **Step 3: Commit the failing contract**

```bash
git add tests/test_analyze_concentration_estimation.py
git commit -m "test: require separated concentration plots"
```

### Task 2: Generate standalone figures from shared renderers

**Files:**
- Modify: `scripts/analyze_concentration_estimation.py`
- Test: `tests/test_analyze_concentration_estimation.py`

- [ ] **Step 1: Extract shared plotting setup, data, and axes renderers**

Add a pyplot loader that always selects the non-interactive backend before
importing `pyplot`:

```python
def load_pyplot():
    try:
        import matplotlib

        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
    except ModuleNotFoundError as error:
        raise RuntimeError(
            "Matplotlib is required for figure generation. "
            "Install matplotlib>=3.8,<4."
        ) from error
    return plt
```

Add a data helper returning the plot series:

```python
def figure_series(rows):
    references = [row.reference_concentration_ug_ml for row in rows]
    estimates = [row.midpoint_estimate_ug_ml for row in rows]
    lower_errors = [row.midpoint_estimate_ug_ml - row.lower_bound_ug_ml for row in rows]
    upper_errors = [row.upper_bound_ug_ml - row.midpoint_estimate_ug_ml for row in rows]
    deviations = [row.signed_deviation_ug_ml for row in rows]
    colors = ["#D55E00" if reference == 0 else "#0072B2" for reference in references]
    return references, estimates, lower_errors, upper_errors, deviations, colors
```

Move the current agreement-axis commands into
`render_agreement_axis(axis, series, panel_label=None)` and the current
deviation-axis commands into
`render_deviation_axis(axis, series, panel_label=None)`. Render a panel label
only when `panel_label` is not `None`.

- [ ] **Step 2: Keep the combined figure using the shared helpers**

The combined writer must call:

```python
series = figure_series(rows)
render_agreement_axis(agreement_axis, series, panel_label="(a)")
render_deviation_axis(deviation_axis, series, panel_label="(b)")
```

It must retain the existing 7.2-by-8.2-inch size and filenames.

- [ ] **Step 3: Add the standalone writer**

Implement:

```python
def write_standalone_figures(output_directory, rows):
    plt = load_pyplot()

    series = figure_series(rows)
    agreement_figure, agreement_axis = plt.subplots(
        figsize=(7.2, 4.8), constrained_layout=True
    )
    render_agreement_axis(agreement_axis, series)
    agreement_figure.savefig(
        output_directory / "concentration_estimate_vs_reference.png", dpi=300
    )
    agreement_figure.savefig(
        output_directory / "concentration_estimate_vs_reference.pdf"
    )
    plt.close(agreement_figure)

    deviation_figure, deviation_axis = plt.subplots(
        figsize=(7.2, 4.8), constrained_layout=True
    )
    render_deviation_axis(deviation_axis, series)
    deviation_figure.savefig(
        output_directory / "concentration_deviation.png", dpi=300
    )
    deviation_figure.savefig(output_directory / "concentration_deviation.pdf")
    plt.close(deviation_figure)
```

Call this function from `generate_outputs()` immediately after the combined
figure writer.

- [ ] **Step 4: Verify GREEN and regression safety**

Run:

```bash
PYTHONDONTWRITEBYTECODE=1 MPLCONFIGDIR=/tmp/spad-mpl-cache XDG_CACHE_HOME=/tmp/spad-xdg-cache /tmp/spad-estimation-venv/bin/python -m unittest tests/test_analyze_concentration_estimation.py -v
npm test
git diff --check
```

Expected: 4 Python tests and 35 application tests PASS; whitespace check exits 0.

- [ ] **Step 5: Commit the generator change**

```bash
git add scripts/analyze_concentration_estimation.py tests/test_analyze_concentration_estimation.py
git commit -m "feat: generate separated concentration plots"
```

### Task 3: Regenerate and visually verify the bundle

**Files:**
- Create: `analysis/concentration_estimation/concentration_estimate_vs_reference.png`
- Create: `analysis/concentration_estimation/concentration_estimate_vs_reference.pdf`
- Create: `analysis/concentration_estimation/concentration_deviation.png`
- Create: `analysis/concentration_estimation/concentration_deviation.pdf`

- [ ] **Step 1: Regenerate all artifacts**

```bash
MPLCONFIGDIR=/tmp/spad-mpl-cache XDG_CACHE_HOME=/tmp/spad-xdg-cache /tmp/spad-estimation-venv/bin/python scripts/analyze_concentration_estimation.py
```

Expected: nine output files exist under `analysis/concentration_estimation/`.

- [ ] **Step 2: Inspect both PNG files**

Use the image viewer to confirm each standalone plot is unclipped, contains the
correct data and reference line, and contains no `(a)` or `(b)` label.

- [ ] **Step 3: Render and inspect both PDFs**

```bash
pdftoppm -png -r 150 analysis/concentration_estimation/concentration_estimate_vs_reference.pdf /tmp/pdfs/concentration_estimate_vs_reference
pdftoppm -png -r 150 analysis/concentration_estimation/concentration_deviation.pdf /tmp/pdfs/concentration_deviation
```

Inspect the rendered pages and confirm they match the standalone PNGs.

- [ ] **Step 4: Commit the four new artifacts**

```bash
git add analysis/concentration_estimation/concentration_estimate_vs_reference.png analysis/concentration_estimation/concentration_estimate_vs_reference.pdf analysis/concentration_estimation/concentration_deviation.png analysis/concentration_estimation/concentration_deviation.pdf
git commit -m "docs: add separated concentration figures"
```

- [ ] **Step 5: Run final verification**

```bash
PYTHONDONTWRITEBYTECODE=1 MPLCONFIGDIR=/tmp/spad-mpl-cache XDG_CACHE_HOME=/tmp/spad-xdg-cache /tmp/spad-estimation-venv/bin/python -m unittest tests/test_analyze_concentration_estimation.py -v
git status --short
```

Expected: all tests PASS and the worktree is clean.

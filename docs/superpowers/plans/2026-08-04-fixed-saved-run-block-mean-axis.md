# Fixed Saved-Run Block-Mean Axis Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Fix only the saved-run 30-second block-mean plot y-axis at 0–300 ug/mL.

**Architecture:** Extend the existing SVG chart helper with one optional fixed y-axis maximum. Pass 300 only from the block-mean chart call, leaving the frame-level chart on its existing automatic scale.

**Tech Stack:** Python 3 standard library, `unittest`, SVG, macOS Quick Look and `sips` for PNG rendering

---

### Task 1: Lock the exported block-mean axis to 0–300 ug/mL

**Files:**
- Modify: `tests/test_analyze_saved_run.py:168-173`
- Modify: `scripts/analyze_saved_run.py:174-190`
- Modify: `scripts/analyze_saved_run.py:345-357`

- [ ] **Step 1: Write the failing integration assertion**

Add the XML import:

```python
from xml.etree import ElementTree
```

Replace the existing block-mean SVG title assertion with:

```python
block_svg_root = ElementTree.fromstring(
    (output_directory / "30s_block_mean_plot.svg").read_text(encoding="utf-8")
)
self.assertIn(
    "30 s Block-Mean Average",
    "".join(block_svg_root.itertext()),
)
y_axis_labels = [
    element.text
    for element in block_svg_root.findall("{http://www.w3.org/2000/svg}text")
    if element.get("x") == "96"
]
self.assertEqual(y_axis_labels, ["0", "60", "120", "180", "240", "300"])
```

- [ ] **Step 2: Run the focused test and verify the intended failure**

Run:

```bash
python3 -m unittest tests.test_analyze_saved_run.SavedRunArtifactTests.test_generates_promised_csv_and_plot_bundle -v
```

Expected: `FAIL` because the current automatically scaled synthetic chart has y-axis labels `0, 10, 20, 30, 40, 50`, not `0, 60, 120, 180, 240, 300`.

- [ ] **Step 3: Add the minimal fixed-axis option**

Change the chart helper signature and y-axis selection to:

```python
def chart_svg(
    points: Sequence[tuple[float, float]],
    title: str,
    x_label: str,
    y_label: str,
    color: str,
    fixed_y_max: float | None = None,
) -> str:
    width, height = 1_200, 700
    left, right, top, bottom = 110, 50, 85, 100
    plot_width = width - left - right
    plot_height = height - top - bottom
    x_max = max((point[0] for point in points), default=30)
    x_max = max(30, math.ceil(x_max / 30) * 30)
    if fixed_y_max is None:
        y_max_value = max((point[1] for point in points), default=1)
        y_max = nice_ceiling(max(10, y_max_value * 1.1))
    else:
        y_max = fixed_y_max
```

Pass the option only when creating the block-mean chart:

```python
block_svg = chart_svg(
    [
        (float(row["window_end_s"]), float(row["mean_concentration_ug_ml"]))
        for row in averages
    ],
    "30 s Block-Mean Average",
    "Active time (s)",
    "Block mean (ug/mL)",
    "#f28b4b",
    fixed_y_max=300,
)
```

Do not pass `fixed_y_max` to the concentration-versus-time chart.

- [ ] **Step 4: Run the focused test and verify it passes**

Run:

```bash
python3 -m unittest tests.test_analyze_saved_run -v
```

Expected: both saved-run analyzer tests pass.

- [ ] **Step 5: Commit the focused implementation**

```bash
git add scripts/analyze_saved_run.py tests/test_analyze_saved_run.py
git commit -m "fix: use fixed block-mean plot axis"
```

### Task 2: Verify the full analysis workflow

**Files:**
- Verify: `scripts/analyze_saved_run.py`
- Verify: `tests/test_analyze_saved_run.py`
- Verify: generated temporary analysis output outside the repository

- [ ] **Step 1: Compile the changed Python files**

Run:

```bash
PYTHONDONTWRITEBYTECODE=1 python3 -m py_compile scripts/analyze_saved_run.py tests/test_analyze_saved_run.py
```

Expected: exit status 0 with no output.

- [ ] **Step 2: Run the complete Python test suite**

Run:

```bash
PYTHONDONTWRITEBYTECODE=1 MPLCONFIGDIR=/tmp/spad-mpl-cache XDG_CACHE_HOME=/tmp/spad-xdg-cache /tmp/spad-estimation-venv/bin/python -m unittest discover -s tests -v
```

Expected: all six Python tests pass.

- [ ] **Step 3: Analyze a representative saved-run ZIP**

Run:

```bash
python3 scripts/analyze_saved_run.py /private/tmp/spad-export-check.wu8Si8/playwright-mcp-artifacts/spad-run-20260803T143234Z.zip --out /private/tmp/spad-fixed-axis-verification
```

Expected: the command reports one complete 30-second block-mean window and writes five output files.

- [ ] **Step 4: Inspect the generated artifacts**

Run:

```bash
file /private/tmp/spad-fixed-axis-verification/30s_block_mean_plot.png
sed -n '1,5p' /private/tmp/spad-fixed-axis-verification/30s_block_means.csv
```

Expected: the PNG is 1200 by 700 pixels, and the CSV retains the existing numerical result. Visually inspect the PNG and confirm its y-axis labels are 0, 60, 120, 180, 240, and 300.

- [ ] **Step 5: Check the final repository scope**

Run:

```bash
git status --short --branch
git diff --check
```

Expected: no whitespace errors; unrelated `.playwright-mcp`, `dist`, `run_01_results`, and README changes remain untouched.

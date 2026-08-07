# Thesis Calibration and Validation Revision Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Make the live SJTU thesis accurately document the deployed linear calibration and the new fixed- and stepped-concentration validation results.

**Architecture:** Treat the deployed calibration contract, fixed-concentration accuracy experiment, and stepped acquisition emulation as separate evidence units. Keep primary equations and headline results in Chapters 5 and 7, while placing the detailed 30-row audit table in an active appendix.

**Tech Stack:** XeLaTeX, SJTU thesis template, authenticated SJTU LaTeX web editor, PNG figures, CSV-derived descriptive statistics.

---

### Task 1: Preserve the approved evidence package

**Files:**
- Inspect: `model_equations.json`
- Inspect: `src/app/utils/concentrationPredictor.js`
- Inspect: `analysis/concentration_estimation/concentration_estimation_results.csv`
- Inspect: `analysis/concentration_estimation/concentration_estimation_summary.csv`
- Inspect: `analysis/concentration_estimation/thesis_results_text.md`
- Inspect: `run_01_results/30s_block_means.csv`

- [ ] **Step 1: Verify the deployed equation and valid range**

Run:

```bash
rg -n 'slope|intercept|valid_concentration_range_ug_ml' model_equations.json
rg -n 'linearModel|concentration =' src/app/utils/concentrationPredictor.js
```

Expected: slope `1.8989778571707154`, intercept `149.32508214196258`, valid range `[0.0, 290.0]`, and an inverse linear calculation in the runtime.

- [ ] **Step 2: Verify the fixed-concentration summary**

Run:

```bash
sed -n '1,220p' analysis/concentration_estimation/thesis_results_text.md
```

Expected: 30 reference levels, bias 5.9547 ug/mL, MAE 11.4853 ug/mL, RMSE 13.0044 ug/mL, MAPE 18.8165 percent excluding zero, OLS slope 0.9237, intercept 17.0114 ug/mL, and R-squared 0.9861.

- [ ] **Step 3: Verify the stepped-run block means**

Run:

```bash
sed -n '1,40p' run_01_results/30s_block_means.csv
```

Expected: 16 complete non-overlapping windows covering 0--480 s of active time.

### Task 2: Upload the two thesis figures

**Files:**
- Source: `analysis/concentration_estimation/concentration_estimation_performance.png`
- Source: `run_01_results/30s_block_mean_plot.png`
- Create in live project: `figures/concentration_estimation_performance.png`
- Create in live project: `figures/stepped_concentration_30s_block_mean.png`

- [ ] **Step 1: Upload the performance figure**

Upload the source PNG into the live project's `figures` directory with the exact name `concentration_estimation_performance.png`.

- [ ] **Step 2: Upload the block-mean figure**

Upload the source PNG into the live project's `figures` directory with the exact name `stepped_concentration_30s_block_mean.png`.

- [ ] **Step 3: Confirm both names in the project tree**

Expected: both files appear under `figures` and can be referenced without spaces or path ambiguity.

### Task 3: Correct the deployed calibration description

**Files:**
- Modify in live project: `contents/chapter_5.tex`

- [ ] **Step 1: Preserve the candidate-model comparison**

Keep the linear, lasso, and quadratic rows as development evidence, but revise the surrounding text so the table does not imply that the best LOCOCV candidate was deployed.

- [ ] **Step 2: Replace the deployed equations**

Use:

```tex
\begin{equation}
Y = 149.325082 + 1.898978C,
\label{eq:final_linear_model}
\end{equation}

\begin{equation}
\widehat{C}=\frac{Y-149.325082}{1.898978}.
\label{eq:linear_inverse}
\end{equation}
```

State that values outside 0--290~$\mu$g/mL are flagged rather than extrapolated and that the model quantifies the static Cy3 surrogate only.

- [ ] **Step 3: Remove stale deployed-quadratic claims**

Delete the deployed quadratic derivative, discriminant/root-selection text, and any statement that the implemented reporting domain is 10--300 ug/mL.

### Task 4: Add the new validation evidence

**Files:**
- Modify in live project: `contents/chapter_validation.tex`

- [ ] **Step 1: Correct the engineering-compliance table**

Change the calibration range row to target `0--290`, actual `0--290`, status `Met`.

- [ ] **Step 2: Add the fixed-concentration method and equations**

Define:

```tex
e_i=\widehat{C}_i-C_i,
\qquad
\mathrm{MAE}=\frac{1}{n}\sum_{i=1}^{n}|e_i|,
\qquad
\mathrm{RMSE}=\sqrt{\frac{1}{n}\sum_{i=1}^{n}e_i^2}.
```

Describe 30 levels from 0 to 290 ug/mL in 10 ug/mL increments, one 120--130 s run per level, the UI midpoint as the estimate, and the displayed bounds as sequential-estimation intervals.

- [ ] **Step 3: Add the fixed-concentration results and figure**

Report bias 5.9547 ug/mL, MAE 11.4853 ug/mL, RMSE 13.0044 ug/mL, MAPE 18.8165 percent excluding zero, maximum absolute deviation 20.82 ug/mL at 40 ug/mL, OLS slope 0.9237, intercept 17.0114 ug/mL, R-squared 0.9861, and interval coverage 7/30. Insert `concentration_estimation_performance.png` with a caption that identifies panel (a) as estimate versus reference and panel (b) as signed deviation.

- [ ] **Step 4: Add the stepped-concentration schedule**

Insert a table with 0 ug/mL for 20 s; 10--100 ug/mL for 6 s each; 110--200 ug/mL for 10 s each; 210--250 ug/mL for 20 s each; 260 ug/mL for 30 s; 270 ug/mL for 40 s; 280 ug/mL for 60 s; and 290 ug/mL for 60 s or the remaining active time.

- [ ] **Step 5: Define the 30 s temporal aggregate**

Use:

```tex
\overline{C}_k=\frac{1}{N_k}\sum_{j\in\mathcal{W}_k}\widehat{C}_j,
```

where `W_k` contains accepted estimates in the kth non-overlapping 30 s active-time window and paused frames are excluded.

- [ ] **Step 6: Add the block-mean result and limitations**

Insert `stepped_concentration_30s_block_mean.png`. Report that the mean rose from 22.36 ug/mL in the first window to 244.66 ug/mL by 210--240 s, after which it fluctuated approximately between 226 and 246 ug/mL. State explicitly that short concentration steps are mixed within windows, manual exchange introduces uncertain transition timing and carry-over, and the experiment does not reproduce Cas12/Cas13 enzyme kinetics.

### Task 5: Add the complete fixed-concentration audit table

**Files:**
- Modify in live project: `contents/appendix_3.tex`
- Source: `analysis/concentration_estimation/concentration_estimation_results.csv`

- [ ] **Step 1: Add a 30-row table**

Create a compact `longtable` with columns for reference concentration, UI midpoint, displayed lower bound, displayed upper bound, and signed deviation. Populate all rows directly from the CSV without rounding beyond two decimal places in the displayed table.

- [ ] **Step 2: Explain table provenance**

State that every row corresponds to one saved real-time UI run and that the intervals are UI sequential-estimation intervals rather than replicate confidence intervals.

### Task 6: Compile and verify the live thesis

**Files:**
- Verify: live compiled PDF
- Verify: `contents/chapter_5.tex`
- Verify: `contents/chapter_validation.tex`
- Verify: `contents/appendix_3.tex`

- [ ] **Step 1: Compile with XeLaTeX**

Use the live editor's Recompile action.

Expected: the PDF build completes without a fatal LaTeX error.

- [ ] **Step 2: Inspect the revised pages**

Confirm that both figures are readable, the schedule and metric tables fit within the margins, equations render correctly, and the appendix table does not overflow.

- [ ] **Step 3: Search for stale deployment claims**

Search active thesis source for `quadratic regression was implemented`, `eq:quadratic_inverse`, and `10--300`.

Expected: no active statement describes the quadratic equation as deployed and no active calibration-domain statement reports 10--300 ug/mL.

- [ ] **Step 4: Record the final verification state**

Report the compiled page count, any non-fatal warnings that remain, and the exact sections and figures added.

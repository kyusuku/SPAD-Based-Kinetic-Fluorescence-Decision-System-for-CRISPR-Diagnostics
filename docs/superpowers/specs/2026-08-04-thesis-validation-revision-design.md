# Thesis Calibration and Validation Revision Design

## Objective

Revise the live SJTU LaTeX thesis so that it describes the deployed linear concentration model, incorporates the new 0--290 ug/mL fixed-concentration validation, and reports the manually stepped run and its 30 s block means without presenting that experiment as genuine Cas12/Cas13 biochemical kinetics.

## Scientific boundaries

- The deployed calibration is the linear forward relation `Y = 149.32508214196258 + 1.8989778571707154 C`, inverted in the user interface as `C_hat = (Y - 149.32508214196258) / 1.8989778571707154`.
- The valid reporting domain is 0--290 ug/mL.
- The 30 fixed-concentration measurements are a descriptive system-level accuracy assessment. Because there is one recorded run per concentration, they do not estimate between-run repeatability or independently prepared sample variation.
- The displayed lower and upper bounds are sequential-estimation intervals conditional on the fixed calibration, not replicate confidence intervals.
- The manually stepped run is a stepped-concentration acquisition emulation. It validates acquisition, pause/resume exclusion, estimation, temporal aggregation, plotting, and response tracking. It is not evidence of Cas12/Cas13 enzymatic kinetics.
- A 30 s block can span multiple manually applied concentration segments, particularly during the short early steps. Each block mean is therefore a temporal aggregate and not a measurement of one nominal concentration.

## Thesis structure

### Calibration chapter

Retain the linear, lasso, and quadratic candidate-model comparison as model-development context. Replace the statement that the quadratic model was implemented with a clear statement that the final browser system deploys the linear model. Replace the quadratic forward/inverse equations and 10--300 ug/mL range with the deployed linear equations and 0--290 ug/mL range.

### Validation chapter

Update the engineering-compliance table to report the actual 0--290 ug/mL calibration domain. Add two distinct sections:

1. **Fixed-concentration estimation performance**: describe the 30 reference levels, one 120--130 s run per level, UI midpoint extraction, deviation definitions, aggregate metrics, the estimate-versus-reference/deviation figure, and the limitations of the single-run design.
2. **Stepped-concentration acquisition emulation**: present the operator's active-time schedule, explain pause/resume and exclusion of paused frames, define non-overlapping 30 s block means, show the block-mean plot, report the qualitative rise and high-concentration plateau, and state the limitations on biochemical interpretation.

### Appendix

Add the complete 30-row fixed-concentration result table so the main chapter remains readable while every reference, midpoint, displayed interval, and signed deviation remains available for audit.

## Figures and data

- Main performance figure: `analysis/concentration_estimation/concentration_estimation_performance.png`.
- Stepped-run figure: `run_01_results/30s_block_mean_plot.png`.
- Fixed-concentration table source: `analysis/concentration_estimation/concentration_estimation_results.csv`.
- Aggregate metrics source: `analysis/concentration_estimation/concentration_estimation_summary.csv` and `analysis/concentration_estimation/thesis_results_text.md`.
- Block-mean source: `run_01_results/30s_block_means.csv`.

## Verification

Compile the live XeLaTeX project, require a successful build, inspect the revised calibration and validation pages visually, check figure legibility and table overflow, and search the active source for stale claims that the quadratic model is deployed or that the valid range is 10--300 ug/mL.

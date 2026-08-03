#!/usr/bin/env python3
"""Generate descriptive concentration-estimation thesis artifacts."""

from __future__ import annotations

import argparse
import csv
import math
from dataclasses import asdict, dataclass
from pathlib import Path
from statistics import fmean
from typing import Any, Sequence


@dataclass(frozen=True)
class RawMeasurement:
    sample_label: str
    reference_concentration_ug_ml: float
    duration_text: str
    lower_bound_ug_ml: float
    midpoint_estimate_ug_ml: float
    upper_bound_ug_ml: float


@dataclass(frozen=True)
class DerivedMeasurement:
    sample_label: str
    reference_concentration_ug_ml: float
    duration_text: str
    duration_seconds: int
    lower_bound_ug_ml: float
    midpoint_estimate_ug_ml: float
    upper_bound_ug_ml: float
    signed_deviation_ug_ml: float
    absolute_deviation_ug_ml: float
    relative_deviation_percent: float | None
    absolute_relative_error_percent: float | None
    interval_contains_reference: bool


RAW_MEASUREMENTS: tuple[RawMeasurement, ...] = (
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


def parse_duration_seconds(value: str) -> int:
    parts = value.split(":")
    if len(parts) != 2 or not all(part.isdigit() for part in parts):
        raise ValueError(f"Duration must use M:SS format: {value!r}")
    minutes, seconds = (int(part) for part in parts)
    if seconds >= 60:
        raise ValueError(f"Duration must use M:SS format: {value!r}")
    return minutes * 60 + seconds


def validate_measurements(measurements: Sequence[RawMeasurement]) -> None:
    if len(measurements) != 30:
        raise ValueError(f"Expected exactly 30 measurements, received {len(measurements)}")

    references = [measurement.reference_concentration_ug_ml for measurement in measurements]
    if references != [float(value) for value in range(0, 300, 10)]:
        raise ValueError("Reference concentrations must equal 0, 10, ..., 290")

    for measurement in measurements:
        duration_seconds = parse_duration_seconds(measurement.duration_text)
        values = (
            measurement.reference_concentration_ug_ml,
            measurement.lower_bound_ug_ml,
            measurement.midpoint_estimate_ug_ml,
            measurement.upper_bound_ug_ml,
        )
        if not 120 <= duration_seconds <= 130:
            raise ValueError("Duration must be between 120 and 130 seconds")
        if not all(math.isfinite(value) for value in values):
            raise ValueError("All values must be finite")
        if not (
            measurement.lower_bound_ug_ml
            <= measurement.midpoint_estimate_ug_ml
            <= measurement.upper_bound_ug_ml
        ):
            raise ValueError("Each row must satisfy lower <= midpoint <= upper")
        displayed_midpoint = (
            measurement.lower_bound_ug_ml + measurement.upper_bound_ug_ml
        ) / 2
        if not math.isclose(
            measurement.midpoint_estimate_ug_ml,
            displayed_midpoint,
            abs_tol=0.011,
        ):
            raise ValueError("Midpoint does not match bounds within UI rounding")


def derive_measurements(
    measurements: Sequence[RawMeasurement],
) -> tuple[DerivedMeasurement, ...]:
    validate_measurements(measurements)
    derived: list[DerivedMeasurement] = []
    for measurement in measurements:
        reference = measurement.reference_concentration_ug_ml
        deviation = measurement.midpoint_estimate_ug_ml - reference
        relative_deviation = None if reference == 0 else 100 * deviation / reference
        absolute_relative_error = (
            None if reference == 0 else 100 * abs(deviation) / reference
        )
        derived.append(
            DerivedMeasurement(
                sample_label=measurement.sample_label,
                reference_concentration_ug_ml=reference,
                duration_text=measurement.duration_text,
                duration_seconds=parse_duration_seconds(measurement.duration_text),
                lower_bound_ug_ml=measurement.lower_bound_ug_ml,
                midpoint_estimate_ug_ml=measurement.midpoint_estimate_ug_ml,
                upper_bound_ug_ml=measurement.upper_bound_ug_ml,
                signed_deviation_ug_ml=deviation,
                absolute_deviation_ug_ml=abs(deviation),
                relative_deviation_percent=relative_deviation,
                absolute_relative_error_percent=absolute_relative_error,
                interval_contains_reference=(
                    measurement.lower_bound_ug_ml
                    <= reference
                    <= measurement.upper_bound_ug_ml
                ),
            )
        )
    return tuple(derived)


def summarize_measurements(
    rows: Sequence[DerivedMeasurement],
) -> dict[str, float | int]:
    if not rows:
        raise ValueError("Cannot summarize an empty measurement collection")

    references = [row.reference_concentration_ug_ml for row in rows]
    estimates = [row.midpoint_estimate_ug_ml for row in rows]
    deviations = [row.signed_deviation_ug_ml for row in rows]
    durations = [row.duration_seconds for row in rows]
    x_mean = fmean(references)
    y_mean = fmean(estimates)
    sxx = sum((value - x_mean) ** 2 for value in references)
    sxy = sum(
        (reference - x_mean) * (estimate - y_mean)
        for reference, estimate in zip(references, estimates, strict=True)
    )
    slope = sxy / sxx
    intercept = y_mean - slope * x_mean
    fitted = [slope * reference + intercept for reference in references]
    residual_sum_squares = sum(
        (estimate - prediction) ** 2
        for estimate, prediction in zip(estimates, fitted, strict=True)
    )
    total_sum_squares = sum((estimate - y_mean) ** 2 for estimate in estimates)
    max_row = max(rows, key=lambda row: row.absolute_deviation_ug_ml)
    nonzero_relative_errors = [
        row.absolute_relative_error_percent
        for row in rows
        if row.absolute_relative_error_percent is not None
    ]
    inclusion_count = sum(row.interval_contains_reference for row in rows)

    return {
        "sample_count": len(rows),
        "bias_ug_ml": fmean(deviations),
        "mae_ug_ml": fmean(row.absolute_deviation_ug_ml for row in rows),
        "rmse_ug_ml": math.sqrt(fmean(deviation**2 for deviation in deviations)),
        "max_absolute_deviation_ug_ml": max_row.absolute_deviation_ug_ml,
        "max_absolute_deviation_reference_ug_ml": (
            max_row.reference_concentration_ug_ml
        ),
        "mape_percent_excluding_zero": fmean(nonzero_relative_errors),
        "ols_slope": slope,
        "ols_intercept_ug_ml": intercept,
        "r_squared": 1 - residual_sum_squares / total_sum_squares,
        "interval_inclusion_count": inclusion_count,
        "interval_inclusion_percent": 100 * inclusion_count / len(rows),
        "duration_min_seconds": min(durations),
        "duration_max_seconds": max(durations),
        "duration_mean_seconds": fmean(durations),
    }


RESULT_FIELDS = (
    "sample_label",
    "reference_concentration_ug_ml",
    "duration_text",
    "duration_seconds",
    "lower_bound_ug_ml",
    "midpoint_estimate_ug_ml",
    "upper_bound_ug_ml",
    "signed_deviation_ug_ml",
    "absolute_deviation_ug_ml",
    "relative_deviation_percent",
    "absolute_relative_error_percent",
    "interval_contains_reference",
)

SUMMARY_METADATA = (
    ("sample_count", "runs", "One run per reference concentration."),
    ("bias_ug_ml", "ug/mL", "Mean signed midpoint-minus-reference deviation."),
    ("mae_ug_ml", "ug/mL", "Mean absolute midpoint deviation."),
    ("rmse_ug_ml", "ug/mL", "Root mean squared midpoint deviation."),
    (
        "max_absolute_deviation_ug_ml",
        "ug/mL",
        "Largest absolute midpoint deviation.",
    ),
    (
        "max_absolute_deviation_reference_ug_ml",
        "ug/mL",
        "Reference concentration at the largest absolute deviation.",
    ),
    (
        "mape_percent_excluding_zero",
        "%",
        "Mean absolute percentage error over nonzero reference levels only.",
    ),
    (
        "ols_slope",
        "dimensionless",
        "OLS association slope; not an accuracy measure.",
    ),
    ("ols_intercept_ug_ml", "ug/mL", "OLS association intercept."),
    (
        "r_squared",
        "dimensionless",
        "OLS association statistic; not an accuracy measure.",
    ),
    (
        "interval_inclusion_count",
        "runs",
        "References inside displayed UI sequential-estimation intervals.",
    ),
    (
        "interval_inclusion_percent",
        "%",
        "Share of references inside displayed UI sequential-estimation intervals.",
    ),
    ("duration_min_seconds", "s", "Shortest acquisition duration."),
    ("duration_max_seconds", "s", "Longest acquisition duration."),
    ("duration_mean_seconds", "s", "Mean acquisition duration."),
)


def format_result_value(field: str, value: Any) -> str:
    if value is None:
        return ""
    if isinstance(value, bool):
        return "true" if value else "false"
    if field == "duration_seconds":
        return str(value)
    if field in {
        "reference_concentration_ug_ml",
        "lower_bound_ug_ml",
        "midpoint_estimate_ug_ml",
        "upper_bound_ug_ml",
        "signed_deviation_ug_ml",
        "absolute_deviation_ug_ml",
    }:
        return f"{float(value):.2f}"
    if field in {
        "relative_deviation_percent",
        "absolute_relative_error_percent",
    }:
        return f"{float(value):.4f}"
    return str(value)


def write_results_csv(path: Path, rows: Sequence[DerivedMeasurement]) -> None:
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=RESULT_FIELDS)
        writer.writeheader()
        for row in rows:
            raw = asdict(row)
            writer.writerow(
                {
                    field: format_result_value(field, raw[field])
                    for field in RESULT_FIELDS
                }
            )


def format_summary_value(metric: str, value: float | int) -> str:
    if metric in {
        "sample_count",
        "interval_inclusion_count",
        "duration_min_seconds",
        "duration_max_seconds",
    }:
        return str(int(value))
    if metric == "max_absolute_deviation_reference_ug_ml":
        return f"{float(value):.2f}"
    return f"{float(value):.4f}"


def write_summary_csv(path: Path, summary: dict[str, float | int]) -> None:
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(
            handle,
            fieldnames=(
                "metric",
                "value",
                "unit",
                "sample_count",
                "interpretation",
            ),
        )
        writer.writeheader()
        for metric, unit, interpretation in SUMMARY_METADATA:
            writer.writerow(
                {
                    "metric": metric,
                    "value": format_summary_value(metric, summary[metric]),
                    "unit": unit,
                    "sample_count": summary["sample_count"],
                    "interpretation": interpretation,
                }
            )


def ensure_plot_dependency() -> None:
    try:
        import matplotlib  # noqa: F401
    except ModuleNotFoundError as error:
        raise RuntimeError(
            "Matplotlib is required before any outputs are written. "
            "Install matplotlib>=3.8,<4."
        ) from error


def load_pyplot() -> Any:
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


PlotSeries = tuple[
    list[float],
    list[float],
    list[float],
    list[float],
    list[float],
    list[str],
]


def figure_series(rows: Sequence[DerivedMeasurement]) -> PlotSeries:
    references = [row.reference_concentration_ug_ml for row in rows]
    estimates = [row.midpoint_estimate_ug_ml for row in rows]
    lower_errors = [
        row.midpoint_estimate_ug_ml - row.lower_bound_ug_ml for row in rows
    ]
    upper_errors = [
        row.upper_bound_ug_ml - row.midpoint_estimate_ug_ml for row in rows
    ]
    deviations = [row.signed_deviation_ug_ml for row in rows]
    colors = [
        "#D55E00" if reference == 0 else "#0072B2"
        for reference in references
    ]
    return references, estimates, lower_errors, upper_errors, deviations, colors


def render_agreement_axis(
    axis: Any,
    series: PlotSeries,
    panel_label: str | None = None,
) -> None:
    references, estimates, lower_errors, upper_errors, _, _ = series
    axis.plot(
        [0, 300],
        [0, 300],
        linestyle="--",
        color="#4D4D4D",
        linewidth=1.4,
        label="Identity (estimate = reference)",
        zorder=1,
    )
    axis.errorbar(
        references[1:],
        estimates[1:],
        yerr=(lower_errors[1:], upper_errors[1:]),
        fmt="o",
        markersize=4.8,
        color="#0072B2",
        ecolor="#56B4E9",
        elinewidth=1.0,
        capsize=2.5,
        label="UI midpoint and displayed interval",
        zorder=2,
    )
    axis.errorbar(
        references[0],
        estimates[0],
        yerr=([lower_errors[0]], [upper_errors[0]]),
        fmt="s",
        markersize=5.5,
        color="#D55E00",
        ecolor="#E69F00",
        elinewidth=1.1,
        capsize=2.5,
        label="Water (0 ug/mL)",
        zorder=3,
    )
    axis.set_xlim(-5, 300)
    axis.set_ylim(-5, 300)
    axis.set_xlabel("Reference concentration (ug/mL)")
    axis.set_ylabel("UI midpoint estimate (ug/mL)")
    if panel_label is not None:
        axis.text(
            0.01,
            0.97,
            panel_label,
            transform=axis.transAxes,
            ha="left",
            va="top",
            fontweight="bold",
        )
    axis.grid(True, color="#D9D9D9", linewidth=0.6, alpha=0.7)
    axis.legend(loc="lower right", frameon=True, fontsize=8.5)


def render_deviation_axis(
    axis: Any,
    series: PlotSeries,
    panel_label: str | None = None,
) -> None:
    references, _, _, _, deviations, colors = series
    axis.scatter(
        references,
        deviations,
        c=colors,
        s=27,
        edgecolors="white",
        linewidths=0.4,
        zorder=2,
    )
    axis.axhline(
        0,
        linestyle="--",
        color="#4D4D4D",
        linewidth=1.4,
    )
    axis.set_xlim(-5, 300)
    axis.set_xlabel("Reference concentration (ug/mL)")
    axis.set_ylabel("Deviation, estimate - reference (ug/mL)")
    if panel_label is not None:
        axis.text(
            0.01,
            0.97,
            panel_label,
            transform=axis.transAxes,
            ha="left",
            va="top",
            fontweight="bold",
        )
    axis.grid(True, color="#D9D9D9", linewidth=0.6, alpha=0.7)


def write_performance_figure(
    png_path: Path,
    pdf_path: Path,
    rows: Sequence[DerivedMeasurement],
) -> None:
    plt = load_pyplot()
    series = figure_series(rows)
    figure, (agreement_axis, deviation_axis) = plt.subplots(
        2,
        1,
        figsize=(7.2, 8.2),
        constrained_layout=True,
    )
    figure.set_facecolor("white")

    render_agreement_axis(agreement_axis, series, panel_label="(a)")
    render_deviation_axis(deviation_axis, series, panel_label="(b)")

    figure.savefig(png_path, dpi=300, facecolor="white")
    figure.savefig(pdf_path, facecolor="white")
    plt.close(figure)


def write_standalone_figures(
    output_directory: Path,
    rows: Sequence[DerivedMeasurement],
) -> None:
    plt = load_pyplot()
    series = figure_series(rows)

    agreement_figure, agreement_axis = plt.subplots(
        figsize=(7.2, 4.8),
        constrained_layout=True,
    )
    agreement_figure.set_facecolor("white")
    render_agreement_axis(agreement_axis, series)
    agreement_figure.savefig(
        output_directory / "concentration_estimate_vs_reference.png",
        dpi=300,
        facecolor="white",
    )
    agreement_figure.savefig(
        output_directory / "concentration_estimate_vs_reference.pdf",
        facecolor="white",
    )
    plt.close(agreement_figure)

    deviation_figure, deviation_axis = plt.subplots(
        figsize=(7.2, 4.8),
        constrained_layout=True,
    )
    deviation_figure.set_facecolor("white")
    render_deviation_axis(deviation_axis, series)
    deviation_figure.savefig(
        output_directory / "concentration_deviation.png",
        dpi=300,
        facecolor="white",
    )
    deviation_figure.savefig(
        output_directory / "concentration_deviation.pdf",
        facecolor="white",
    )
    plt.close(deviation_figure)


def build_thesis_text(summary: dict[str, float | int]) -> str:
    return f"""# Suggested Thesis Text

## Methods

Descriptive concentration-estimation performance was examined at 30 reference
levels from 0 to 290 ug/mL in 10 ug/mL increments. One real-time user-interface
run was recorded per level; acquisition durations ranged from {summary['duration_min_seconds']:.0f} to {summary['duration_max_seconds']:.0f} seconds.
The displayed interval midpoint was treated as the point estimate, and
signed deviation was defined as the midpoint estimate minus the reference
concentration. The displayed lower and upper values were retained as UI
sequential-estimation intervals. They were not treated as replicate-based
confidence intervals.

## Results

Across the 30 concentration levels, the mean signed deviation was
{summary['bias_ug_ml']:.2f} ug/mL, indicating an average positive offset. The
MAE was {summary['mae_ug_ml']:.2f} ug/mL and the RMSE was
{summary['rmse_ug_ml']:.2f} ug/mL. The largest absolute deviation was
{summary['max_absolute_deviation_ug_ml']:.2f} ug/mL at a reference concentration
of {summary['max_absolute_deviation_reference_ug_ml']:.0f} ug/mL. MAPE across
the 29 nonzero levels was {summary['mape_percent_excluding_zero']:.2f}%; the
water condition was excluded because percentage error is undefined at zero.
The midpoint estimates were strongly associated with the reference series
(OLS slope {summary['ols_slope']:.3f}, intercept
{summary['ols_intercept_ug_ml']:.2f} ug/mL, R-squared
{summary['r_squared']:.4f}), although association alone does not demonstrate
analytical accuracy. The reference value fell within the displayed UI interval
for {summary['interval_inclusion_count']:.0f} of {summary['sample_count']:.0f}
measurements ({summary['interval_inclusion_percent']:.1f}%).

## Figure Caption

Concentration-estimation performance of the real-time SPAD dashboard over the
0-290 ug/mL reference range. (a) UI midpoint estimate versus reference
concentration; vertical bars show the displayed UI sequential-estimation
intervals, and the dashed line denotes ideal identity. (b) Signed estimation
deviation, calculated as midpoint estimate minus reference concentration. Each
reference level was measured once, with acquisition durations of {summary['duration_min_seconds']:.0f} to {summary['duration_max_seconds']:.0f} seconds.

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
"""


def generate_outputs(output_directory: Path) -> None:
    ensure_plot_dependency()
    rows = derive_measurements(RAW_MEASUREMENTS)
    summary = summarize_measurements(rows)
    output_directory.mkdir(parents=True, exist_ok=True)

    write_results_csv(
        output_directory / "concentration_estimation_results.csv",
        rows,
    )
    write_summary_csv(
        output_directory / "concentration_estimation_summary.csv",
        summary,
    )
    write_performance_figure(
        output_directory / "concentration_estimation_performance.png",
        output_directory / "concentration_estimation_performance.pdf",
        rows,
    )
    write_standalone_figures(output_directory, rows)
    (output_directory / "thesis_results_text.md").write_text(
        build_thesis_text(summary),
        encoding="utf-8",
    )


def main() -> None:
    parser = argparse.ArgumentParser(
        description=(
            "Generate descriptive concentration-estimation thesis artifacts."
        )
    )
    parser.add_argument(
        "--output-directory",
        type=Path,
        default=Path("analysis/concentration_estimation"),
    )
    arguments = parser.parse_args()
    try:
        generate_outputs(arguments.output_directory)
    except (RuntimeError, ValueError) as error:
        raise SystemExit(str(error)) from error
    print(
        "Generated concentration-estimation artifacts in "
        f"{arguments.output_directory}"
    )


if __name__ == "__main__":
    main()

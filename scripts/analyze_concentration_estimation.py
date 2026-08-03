#!/usr/bin/env python3
"""Generate descriptive concentration-estimation thesis artifacts."""

from __future__ import annotations

import math
from dataclasses import dataclass
from statistics import fmean
from typing import Sequence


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

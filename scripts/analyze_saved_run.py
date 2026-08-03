#!/usr/bin/env python3
"""Reproduce saved-run concentration plots from a SPAD run ZIP."""

from __future__ import annotations

import argparse
import csv
import json
import math
import shutil
import subprocess
import tempfile
import zipfile
from pathlib import Path
from statistics import fmean
from typing import Any, Sequence
from xml.sax.saxutils import escape


WINDOW_MS = 30_000


def compact_number(value: float) -> str:
    if math.isclose(value, round(value), abs_tol=1e-12):
        return str(int(round(value)))
    return f"{value:.12g}"


def calculate_thirty_second_averages(
    blocks: Sequence[dict[str, float]],
    active_duration_ms: float,
) -> list[dict[str, float | int]]:
    """Match the UI rule: equal-weight block means in complete active-time windows."""
    completed_window_end_ms = int(active_duration_ms // WINDOW_MS) * WINDOW_MS
    averages: list[dict[str, float | int]] = []
    for window_end_ms in range(WINDOW_MS, completed_window_end_ms + 1, WINDOW_MS):
        window_start_ms = window_end_ms - WINDOW_MS
        concentrations = [
            float(block["concentration"])
            for block in blocks
            if window_start_ms < float(block["time_ms"]) <= window_end_ms
        ]
        if not concentrations:
            continue
        averages.append(
            {
                "window_index": window_end_ms // WINDOW_MS,
                "window_start_s": window_start_ms // 1_000,
                "window_end_s": window_end_ms // 1_000,
                "block_count": len(concentrations),
                "mean_concentration_ug_ml": fmean(concentrations),
            }
        )
    return averages


def read_archive_text(archive: zipfile.ZipFile, filename: str) -> str:
    try:
        return archive.read(filename).decode("utf-8-sig")
    except KeyError as error:
        raise ValueError(f"Saved run is missing required file: {filename}") from error
    except UnicodeDecodeError as error:
        raise ValueError(f"Saved run file is not valid UTF-8: {filename}") from error


def finite_float(value: Any, label: str) -> float:
    try:
        result = float(value)
    except (TypeError, ValueError) as error:
        raise ValueError(f"Invalid {label}: {value!r}") from error
    if not math.isfinite(result):
        raise ValueError(f"Invalid {label}: {value!r}")
    return result


def load_archive(archive_path: Path) -> dict[str, Any]:
    if not archive_path.is_file():
        raise FileNotFoundError(f"Saved run ZIP not found: {archive_path}")
    if not zipfile.is_zipfile(archive_path):
        raise ValueError(f"Not a valid ZIP archive: {archive_path}")

    with zipfile.ZipFile(archive_path) as archive:
        try:
            metadata = json.loads(read_archive_text(archive, "metadata.json"))
        except json.JSONDecodeError as error:
            raise ValueError("metadata.json is not valid JSON") from error
        events_text = read_archive_text(archive, "events.csv")
        timeline_text = read_archive_text(archive, "timeline.csv")

    active_duration_ms = finite_float(
        metadata.get("durations", {}).get("activeMs"),
        "metadata durations.activeMs",
    )
    if active_duration_ms < 0:
        raise ValueError("metadata durations.activeMs must be non-negative")

    blocks: list[dict[str, float]] = []
    for row_number, row in enumerate(csv.DictReader(events_text.splitlines()), start=2):
        if row.get("type") != "block_completed":
            continue
        try:
            event_data = json.loads(row.get("data_json") or "")
            block = event_data["block"]
        except (json.JSONDecodeError, KeyError, TypeError) as error:
            raise ValueError(
                f"Invalid block_completed event at events.csv row {row_number}"
            ) from error
        blocks.append(
            {
                "time_ms": finite_float(block.get("timeMs"), "block timeMs"),
                "concentration": finite_float(
                    block.get("concentration"), "block concentration"
                ),
            }
        )

    concentration_points: list[dict[str, float | int | str]] = []
    for row_number, row in enumerate(csv.DictReader(timeline_text.splitlines()), start=2):
        if row.get("status") != "valid":
            continue
        active_time_ms = finite_float(
            row.get("active_time_ms"), f"timeline active time at row {row_number}"
        )
        concentration = finite_float(
            row.get("predicted_concentration_ug_ml"),
            f"timeline concentration at row {row_number}",
        )
        signal = finite_float(
            row.get("signal_counts"), f"timeline signal at row {row_number}"
        )
        concentration_points.append(
            {
                "frame_index": int(row.get("frame_index") or 0),
                "active_time_s": active_time_ms / 1_000,
                "predicted_concentration_ug_ml": concentration,
                "signal_counts": signal,
                "wall_time_utc": row.get("wall_time_utc") or "",
            }
        )

    return {
        "metadata": metadata,
        "active_duration_ms": active_duration_ms,
        "blocks": blocks,
        "concentration_points": concentration_points,
    }


def write_csv(path: Path, fieldnames: Sequence[str], rows: Sequence[dict[str, Any]]) -> None:
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        for row in rows:
            writer.writerow(
                {
                    key: compact_number(value) if isinstance(value, float) else value
                    for key, value in row.items()
                }
            )


def nice_ceiling(value: float) -> float:
    if value <= 0:
        return 1
    exponent = math.floor(math.log10(value))
    base = 10**exponent
    fraction = value / base
    for candidate in (1, 2, 2.5, 5, 10):
        if fraction <= candidate:
            return candidate * base
    return 10 * base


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

    def sx(value: float) -> float:
        return left + (value / x_max) * plot_width

    def sy(value: float) -> float:
        return top + plot_height - (value / y_max) * plot_height

    elements = [
        '<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="700" viewBox="0 0 1200 700">',
        '<rect width="1200" height="700" fill="white"/>',
        '<style>text{font-family:Arial,Helvetica,sans-serif;fill:#263238}</style>',
        f'<text x="600" y="42" text-anchor="middle" font-size="26" font-weight="700">{escape(title)}</text>',
    ]

    for index in range(6):
        value = y_max * index / 5
        y = sy(value)
        elements.extend(
            (
                f'<line x1="{left}" y1="{y:.2f}" x2="{left + plot_width}" y2="{y:.2f}" stroke="#dfe6eb" stroke-width="1"/>',
                f'<text x="{left - 14}" y="{y + 5:.2f}" text-anchor="end" font-size="15">{escape(compact_number(value))}</text>',
            )
        )

    x_tick_count = max(1, int(x_max // 30))
    for index in range(x_tick_count + 1):
        value = index * 30
        x = sx(value)
        elements.extend(
            (
                f'<line x1="{x:.2f}" y1="{top}" x2="{x:.2f}" y2="{top + plot_height}" stroke="#eef2f5" stroke-width="1"/>',
                f'<text x="{x:.2f}" y="{top + plot_height + 28}" text-anchor="middle" font-size="15">{value}</text>',
            )
        )

    elements.extend(
        (
            f'<line x1="{left}" y1="{top + plot_height}" x2="{left + plot_width}" y2="{top + plot_height}" stroke="#455a64" stroke-width="2"/>',
            f'<line x1="{left}" y1="{top}" x2="{left}" y2="{top + plot_height}" stroke="#455a64" stroke-width="2"/>',
            f'<text x="{left + plot_width / 2:.2f}" y="{height - 32}" text-anchor="middle" font-size="18">{escape(x_label)}</text>',
            f'<text x="30" y="{top + plot_height / 2:.2f}" text-anchor="middle" font-size="18" transform="rotate(-90 30 {top + plot_height / 2:.2f})">{escape(y_label)}</text>',
        )
    )

    if points:
        coordinates = " ".join(f"{sx(x):.2f},{sy(y):.2f}" for x, y in points)
        elements.append(
            f'<polyline points="{coordinates}" fill="none" stroke="{color}" stroke-width="4" stroke-linejoin="round" stroke-linecap="round"/>'
        )
        elements.extend(
            f'<circle cx="{sx(x):.2f}" cy="{sy(y):.2f}" r="6" fill="{color}" stroke="white" stroke-width="2"/>'
            for x, y in points
        )
    else:
        elements.append(
            f'<text x="{left + plot_width / 2:.2f}" y="{top + plot_height / 2:.2f}" text-anchor="middle" font-size="20" fill="#78909c">No complete data points</text>'
        )

    elements.append("</svg>\n")
    return "\n".join(elements)


def svg_to_png(svg_text: str, output_path: Path) -> None:
    quick_look = shutil.which("qlmanage")
    sips = shutil.which("sips")
    if quick_look is None or sips is None:
        raise RuntimeError(
            "PNG export requires the macOS 'qlmanage' and 'sips' commands. "
            "The CSV and SVG files remain usable on other platforms."
        )

    # Quick Look emits square thumbnails and otherwise crops a landscape SVG.
    # Center the chart in a square canvas, render it, then crop back to 1200x700.
    wrapped_svg = (
        '<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="1200" '
        'viewBox="0 0 1200 1200">'
        '<rect width="1200" height="1200" fill="white"/>'
        '<svg x="0" y="250" width="1200" height="700" viewBox="0 0 1200 700">'
        f"{svg_text}"
        "</svg></svg>"
    )
    with tempfile.TemporaryDirectory(
        prefix="spad_plot_", dir=output_path.parent
    ) as temporary_directory_name:
        temporary_directory = Path(temporary_directory_name)
        temporary_svg = temporary_directory / "chart.svg"
        temporary_svg.write_text(wrapped_svg, encoding="utf-8")
        quick_look_png = temporary_directory / "chart.svg.png"

        try:
            subprocess.run(
                [
                    quick_look,
                    "-t",
                    "-s",
                    "1200",
                    "-o",
                    str(temporary_directory),
                    str(temporary_svg),
                ],
                check=True,
                capture_output=True,
                text=True,
            )
            if not quick_look_png.is_file():
                raise RuntimeError("macOS Quick Look did not create a PNG thumbnail")
            subprocess.run(
                [
                    sips,
                    "-c",
                    "700",
                    "1200",
                    str(quick_look_png),
                    "--out",
                    str(output_path),
                ],
                check=True,
                capture_output=True,
                text=True,
            )
        except subprocess.CalledProcessError as error:
            details = (error.stderr or error.stdout).strip()
            raise RuntimeError(f"Could not create PNG plot: {details}") from error


def analyze_archive(archive_path: Path, output_directory: Path) -> dict[str, int]:
    run = load_archive(archive_path)
    averages = calculate_thirty_second_averages(
        run["blocks"], run["active_duration_ms"]
    )
    concentration_points = run["concentration_points"]
    output_directory.mkdir(parents=True, exist_ok=True)

    write_csv(
        output_directory / "30s_block_means.csv",
        (
            "window_index",
            "window_start_s",
            "window_end_s",
            "block_count",
            "mean_concentration_ug_ml",
        ),
        averages,
    )
    write_csv(
        output_directory / "concentration_vs_time.csv",
        (
            "frame_index",
            "active_time_s",
            "predicted_concentration_ug_ml",
            "signal_counts",
            "wall_time_utc",
        ),
        concentration_points,
    )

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
    block_svg_path = output_directory / "30s_block_mean_plot.svg"
    block_svg_path.write_text(block_svg, encoding="utf-8")
    svg_to_png(block_svg, output_directory / "30s_block_mean_plot.png")

    concentration_svg = chart_svg(
        [
            (
                float(row["active_time_s"]),
                float(row["predicted_concentration_ug_ml"]),
            )
            for row in concentration_points
        ],
        "Concentration vs Active Time",
        "Active time (s)",
        "Predicted concentration (ug/mL)",
        "#4f9eff",
    )
    svg_to_png(concentration_svg, output_directory / "concentration_vs_time.png")

    return {
        "frame_count": len(concentration_points),
        "block_count": len(run["blocks"]),
        "thirty_second_window_count": len(averages),
    }


def main() -> int:
    parser = argparse.ArgumentParser(
        description=(
            "Reproduce the dashboard's complete-window 30 s block-mean average "
            "and concentration-time plots from a saved SPAD run ZIP."
        )
    )
    parser.add_argument("archive", type=Path, help="Path to spad_run_*.zip")
    parser.add_argument("--out", required=True, type=Path, help="Output directory")
    args = parser.parse_args()

    try:
        summary = analyze_archive(args.archive, args.out)
    except (FileNotFoundError, ValueError, RuntimeError, zipfile.BadZipFile) as error:
        parser.error(str(error))

    print(f"Read {summary['frame_count']} valid concentration frames")
    print(f"Read {summary['block_count']} completed 2 s blocks")
    print(
        "Wrote "
        f"{summary['thirty_second_window_count']} complete 30 s block-mean windows "
        f"to {args.out}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

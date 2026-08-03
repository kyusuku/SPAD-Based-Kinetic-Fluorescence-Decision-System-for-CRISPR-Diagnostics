from __future__ import annotations

import csv
import io
import json
import tempfile
import unittest
import zipfile
from pathlib import Path
from xml.etree import ElementTree

from scripts.analyze_saved_run import analyze_archive, calculate_thirty_second_averages


def write_test_archive(path: Path) -> None:
    events_stream = io.StringIO(newline="")
    events_writer = csv.DictWriter(
        events_stream,
        fieldnames=(
            "event_index",
            "type",
            "active_time_ms",
            "wall_time_utc",
            "data_json",
        ),
    )
    events_writer.writeheader()
    for index, time_seconds in enumerate(range(2, 64, 2)):
        events_writer.writerow(
            {
                "event_index": index,
                "type": "block_completed",
                "active_time_ms": time_seconds * 1_000,
                "wall_time_utc": "2026-08-03T00:00:00.000Z",
                "data_json": json.dumps(
                    {
                        "block": {
                            "timeMs": time_seconds * 1_000,
                            "concentration": index + 1,
                            "frameCount": 4,
                        }
                    }
                ),
            }
        )

    timeline_stream = io.StringIO(newline="")
    timeline_writer = csv.DictWriter(
        timeline_stream,
        fieldnames=(
            "frame_index",
            "active_time_ms",
            "wall_time_utc",
            "signal_counts",
            "predicted_concentration_ug_ml",
            "status",
            "block_index",
            "packet_byte_length",
        ),
    )
    timeline_writer.writeheader()
    timeline_writer.writerows(
        (
            {
                "frame_index": 0,
                "active_time_ms": 1_000,
                "wall_time_utc": "2026-08-03T00:00:01.000Z",
                "signal_counts": 160,
                "predicted_concentration_ug_ml": 5,
                "status": "valid",
                "block_index": 0,
                "packet_byte_length": 8199,
            },
            {
                "frame_index": 1,
                "active_time_ms": 3_000,
                "wall_time_utc": "2026-08-03T00:00:03.000Z",
                "signal_counts": 170,
                "predicted_concentration_ug_ml": 10,
                "status": "valid",
                "block_index": 1,
                "packet_byte_length": 8199,
            },
            {
                "frame_index": 2,
                "active_time_ms": 5_000,
                "wall_time_utc": "2026-08-03T00:00:05.000Z",
                "signal_counts": 999,
                "predicted_concentration_ug_ml": 999,
                "status": "out_of_range",
                "block_index": 2,
                "packet_byte_length": 8199,
            },
        )
    )

    metadata = {
        "schemaVersion": 1,
        "runId": "test-run",
        "durations": {"activeMs": 65_000, "wallMs": 70_000},
    }
    with zipfile.ZipFile(path, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        archive.writestr("raw_packets.txt", "7E E7 05 40 00 00 6A\n")
        archive.writestr("timeline.csv", timeline_stream.getvalue())
        archive.writestr("events.csv", events_stream.getvalue())
        archive.writestr("metadata.json", json.dumps(metadata))


class SavedRunCalculationTests(unittest.TestCase):
    def test_matches_ui_complete_window_rule(self) -> None:
        blocks = [
            {"time_ms": seconds * 1_000, "concentration": index + 1}
            for index, seconds in enumerate(range(2, 64, 2))
        ]

        averages = calculate_thirty_second_averages(blocks, active_duration_ms=65_000)

        self.assertEqual(len(averages), 2)
        self.assertEqual(averages[0]["window_end_s"], 30)
        self.assertEqual(averages[0]["block_count"], 15)
        self.assertEqual(averages[0]["mean_concentration_ug_ml"], 8)
        self.assertEqual(averages[1]["window_end_s"], 60)
        self.assertEqual(averages[1]["block_count"], 15)
        self.assertEqual(averages[1]["mean_concentration_ug_ml"], 23)


class SavedRunArtifactTests(unittest.TestCase):
    def test_generates_promised_csv_and_plot_bundle(self) -> None:
        with tempfile.TemporaryDirectory() as temp_directory:
            root = Path(temp_directory)
            archive_path = root / "spad_run_test.zip"
            output_directory = root / "results"
            write_test_archive(archive_path)

            summary = analyze_archive(archive_path, output_directory)

            self.assertEqual(summary["frame_count"], 2)
            self.assertEqual(summary["block_count"], 31)
            self.assertEqual(summary["thirty_second_window_count"], 2)
            self.assertEqual(
                {path.name for path in output_directory.iterdir()},
                {
                    "30s_block_means.csv",
                    "30s_block_mean_plot.png",
                    "30s_block_mean_plot.svg",
                    "concentration_vs_time.csv",
                    "concentration_vs_time.png",
                },
            )

            with (output_directory / "30s_block_means.csv").open(
                encoding="utf-8", newline=""
            ) as handle:
                rows = list(csv.DictReader(handle))
            self.assertEqual([row["window_end_s"] for row in rows], ["30", "60"])
            self.assertEqual(rows[0]["mean_concentration_ug_ml"], "8")
            self.assertEqual(rows[1]["mean_concentration_ug_ml"], "23")

            with (output_directory / "concentration_vs_time.csv").open(
                encoding="utf-8", newline=""
            ) as handle:
                concentration_rows = list(csv.DictReader(handle))
            self.assertEqual(len(concentration_rows), 2)
            self.assertEqual(concentration_rows[-1]["active_time_s"], "3")
            self.assertEqual(
                concentration_rows[-1]["predicted_concentration_ug_ml"], "10"
            )

            block_svg_root = ElementTree.fromstring(
                (output_directory / "30s_block_mean_plot.svg").read_text(
                    encoding="utf-8"
                )
            )
            self.assertIn(
                "30 s Block-Mean Average",
                "".join(block_svg_root.itertext()),
            )
            y_axis_labels = [
                element.text
                for element in block_svg_root.findall(
                    "{http://www.w3.org/2000/svg}text"
                )
                if element.get("x") == "96"
            ]
            self.assertEqual(
                y_axis_labels,
                ["0", "60", "120", "180", "240", "300"],
            )
            for filename in (
                "30s_block_mean_plot.png",
                "concentration_vs_time.png",
            ):
                self.assertTrue(
                    (output_directory / filename)
                    .read_bytes()
                    .startswith(b"\x89PNG\r\n\x1a\n")
                )


if __name__ == "__main__":
    unittest.main()

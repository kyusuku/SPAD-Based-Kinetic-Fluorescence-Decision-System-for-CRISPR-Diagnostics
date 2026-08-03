from __future__ import annotations

import csv
import tempfile
import unittest
from pathlib import Path

from scripts.analyze_concentration_estimation import (
    RAW_MEASUREMENTS,
    derive_measurements,
    generate_outputs,
    parse_duration_seconds,
    summarize_measurements,
    validate_measurements,
)


class ConcentrationEstimationCalculationTests(unittest.TestCase):
    def test_duration_parser(self) -> None:
        self.assertEqual(parse_duration_seconds("2:00"), 120)
        self.assertEqual(parse_duration_seconds("2:10"), 130)
        with self.assertRaisesRegex(ValueError, "M:SS"):
            parse_duration_seconds("120")

    def test_derived_rows(self) -> None:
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

    def test_summary_metrics(self) -> None:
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


class ConcentrationEstimationArtifactTests(unittest.TestCase):
    def test_complete_bundle(self) -> None:
        with tempfile.TemporaryDirectory() as temp_directory:
            output_directory = Path(temp_directory)
            generate_outputs(output_directory)
            expected = {
                "concentration_estimation_results.csv",
                "concentration_estimation_summary.csv",
                "concentration_estimation_performance.png",
                "concentration_estimation_performance.pdf",
                "concentration_estimate_vs_reference.png",
                "concentration_estimate_vs_reference.pdf",
                "concentration_deviation.png",
                "concentration_deviation.pdf",
                "thesis_results_text.md",
            }
            self.assertEqual(
                {path.name for path in output_directory.iterdir()},
                expected,
            )

            results_path = output_directory / "concentration_estimation_results.csv"
            with results_path.open(encoding="utf-8", newline="") as handle:
                rows = list(csv.DictReader(handle))
            self.assertEqual(len(rows), 30)
            self.assertEqual(rows[0]["sample_label"], "water")
            self.assertEqual(rows[0]["duration_seconds"], "127")
            self.assertEqual(rows[0]["relative_deviation_percent"], "")
            self.assertEqual(rows[4]["signed_deviation_ug_ml"], "20.82")

            summary_path = output_directory / "concentration_estimation_summary.csv"
            with summary_path.open(encoding="utf-8", newline="") as handle:
                summary = {row["metric"]: row for row in csv.DictReader(handle)}
            self.assertEqual(summary["sample_count"]["value"], "30")
            self.assertEqual(summary["mae_ug_ml"]["value"], "11.4853")
            self.assertEqual(summary["interval_inclusion_count"]["value"], "7")

            for filename in (
                "concentration_estimation_performance.png",
                "concentration_estimate_vs_reference.png",
                "concentration_deviation.png",
            ):
                self.assertTrue(
                    (output_directory / filename)
                    .read_bytes()
                    .startswith(b"\x89PNG\r\n\x1a\n")
                )

            for filename in (
                "concentration_estimation_performance.pdf",
                "concentration_estimate_vs_reference.pdf",
                "concentration_deviation.pdf",
            ):
                self.assertTrue(
                    (output_directory / filename).read_bytes().startswith(b"%PDF")
                )

            thesis_text = (
                output_directory / "thesis_results_text.md"
            ).read_text(encoding="utf-8")
            self.assertIn("MAE was 11.49 ug/mL", thesis_text)
            self.assertIn("7 of 30", thesis_text)
            self.assertIn("120 to 130 seconds", thesis_text)
            self.assertNotIn("validated accuracy", thesis_text.lower())


if __name__ == "__main__":
    unittest.main()

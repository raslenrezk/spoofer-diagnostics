import json
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from io import StringIO
from pathlib import Path
from unittest.mock import patch

from hwdiag.cli import main


class CliTests(unittest.TestCase):
    def setUp(self):
        self.report = {
            "mode": "read_only",
            "inventory": {"source": "fixture"},
            "checks": [{"name": "Example check", "status": "INFO", "detail": "Fixture evidence"}],
        }

    @patch("hwdiag.cli.run_scan")
    def test_json_cli_uses_shared_scan_service_and_includes_checks(self, run_scan):
        run_scan.return_value = self.report
        with patch("sys.argv", ["hwdiag", "scan", "--format", "json"]), patch("builtins.print") as output:
            self.assertEqual(main(), 0)
        run_scan.assert_called_once_with()
        document = json.loads(output.call_args.args[0])
        self.assertEqual(document["checks"][0]["name"], "Example check")

    @patch("hwdiag.cli.run_scan")
    def test_html_cli_exports_complete_report_to_file(self, run_scan):
        run_scan.return_value = self.report
        with tempfile.TemporaryDirectory() as directory:
            destination = Path(directory) / "reports" / "diagnostics.html"
            args = ["hwdiag", "scan", "--format", "html", "--output", str(destination)]
            output = StringIO()
            with patch("sys.argv", args), redirect_stdout(output):
                self.assertEqual(main(), 0)
            rendered = destination.read_text(encoding="utf-8")
            self.assertIn("<!doctype html>", rendered.lower())
            self.assertIn("Example check", rendered)
            self.assertIn("Fixture evidence", rendered)
            self.assertIn("Report saved to:", output.getvalue())

    @patch("hwdiag.cli.run_scan")
    def test_text_cli_writes_complete_report_to_stdout(self, run_scan):
        run_scan.return_value = self.report
        output = StringIO()
        with patch("sys.argv", ["hwdiag", "scan", "--format", "text"]), redirect_stdout(output):
            self.assertEqual(main(), 0)
        self.assertIn("Example check", output.getvalue())
        self.assertIn("Fixture evidence", output.getvalue())

    def test_output_write_failure_returns_nonzero(self):
        with tempfile.TemporaryDirectory() as directory:
            with patch("sys.argv", ["hwdiag", "scan", "--output", directory]), patch(
                "hwdiag.cli.run_scan", return_value=self.report
            ), redirect_stdout(StringIO()):
                self.assertEqual(main(), 2)

    def test_scan_failure_returns_nonzero_without_fake_report(self):
        error_output = StringIO()
        with patch("sys.argv", ["hwdiag", "scan"]), patch(
            "hwdiag.cli.run_scan", side_effect=RuntimeError("PowerShell unavailable")
        ), redirect_stdout(StringIO()), redirect_stderr(error_output):
            self.assertEqual(main(), 1)
        self.assertIn("Scan failed: PowerShell unavailable", error_output.getvalue())


if __name__ == "__main__":
    unittest.main()

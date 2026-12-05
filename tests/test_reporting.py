import json
import unittest

from hwdiag.diagnostics import run_checks
from hwdiag.reporting import build_report, render_html, render_json, render_text


class ReportingTests(unittest.TestCase):
    def setUp(self):
        self.inventory = {
            "source": "test_fixture",
            "operating_system": {"Caption": "Test OS"},
            "computer": {"Manufacturer": "Example", "TotalPhysicalMemory": 16 * 1024 ** 3},
            "processor": {"Name": "Example CPU"},
            "baseboard": {"Product": "Example Board"},
            "bios": {"SMBIOSBIOSVersion": "1.0"},
            "graphics": [{"Name": "Example GPU"}],
            "memory_modules": [],
            "disks": [],
            "network_adapters": [],
        }

    def test_report_declares_read_only_mode(self):
        report = build_report(self.inventory)
        self.assertEqual(report["mode"], "read_only")
        self.assertEqual(report["inventory"], self.inventory)

    def test_json_is_valid_and_preserves_inventory(self):
        report = build_report(self.inventory)
        decoded = json.loads(render_json(report))
        self.assertEqual(decoded["inventory"]["processor"]["Name"], "Example CPU")

    def test_text_report_discloses_read_only_mode(self):
        output = render_text(build_report(self.inventory))
        self.assertIn("Collection mode: READ ONLY", output)
        self.assertIn("Unique hardware identifiers and serial numbers are not collected.", output)

    def test_html_escapes_untrusted_values(self):
        inventory = {**self.inventory, "processor": {"Name": "<script>alert(1)</script>"}}
        output = render_html(build_report(inventory))
        self.assertNotIn("<script>alert(1)</script>", output)
        self.assertIn("&lt;script&gt;", output)

    def test_diagnostics_return_evidence_based_results(self):
        checks = run_checks(self.inventory)
        self.assertTrue(any(item["name"] == "Processor detected" and item["status"] == "OK" for item in checks))
        self.assertTrue(any(item["name"] == "Installed memory" and item["status"] == "OK" for item in checks))

    def test_low_memory_is_warning(self):
        inventory = {**self.inventory, "computer": {"TotalPhysicalMemory": 2 * 1024 ** 3}}
        checks = run_checks(inventory)
        memory = next(item for item in checks if item["name"] == "Installed memory")
        self.assertEqual(memory["status"], "WARNING")


if __name__ == "__main__":
    unittest.main()

import json
import unittest

from hwdiag.reporting import build_report, render_json, render_text


class ReportingTests(unittest.TestCase):
    def setUp(self):
        self.inventory = {
            "source": "test_fixture",
            "operating_system": {"Caption": "Test OS"},
            "computer": {"Manufacturer": "Example"},
            "processor": {"Name": "Example CPU"},
            "baseboard": {},
            "bios": {},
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


if __name__ == "__main__":
    unittest.main()

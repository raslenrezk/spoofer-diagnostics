import unittest
from unittest.mock import patch

from hwdiag.service import run_scan


class ScanServiceTests(unittest.TestCase):
    @patch("hwdiag.service.collect_inventory")
    @patch("hwdiag.service.build_report")
    @patch("hwdiag.service.run_checks")
    def test_scan_service_composes_inventory_report_and_checks(
        self, run_checks, build_report, collect_inventory
    ):
        inventory = {"source": "fixture", "processor": {"Name": "Test CPU"}}
        report = {"inventory": inventory}
        checks = [{"name": "Example", "status": "INFO", "detail": "Fixture"}]
        collect_inventory.return_value = inventory
        build_report.return_value = report
        run_checks.return_value = checks

        result = run_scan()

        collect_inventory.assert_called_once_with()
        build_report.assert_called_once_with(inventory)
        run_checks.assert_called_once_with(inventory)
        self.assertIs(result, report)
        self.assertEqual(result["checks"], checks)

    @patch("hwdiag.service.collect_inventory", side_effect=RuntimeError("collector unavailable"))
    def test_scan_service_propagates_collection_failures(self, _collect_inventory):
        with self.assertRaisesRegex(RuntimeError, "collector unavailable"):
            run_scan()


if __name__ == "__main__":
    unittest.main()

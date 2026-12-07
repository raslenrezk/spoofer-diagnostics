import os
import unittest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ.setdefault("QT_QUICK_BACKEND", "software")

from hwdiag.qt_app import DiagnosticsController, validate_qml_startup


class QtControllerTests(unittest.TestCase):
    def setUp(self):
        self.controller = DiagnosticsController()
        self.controller._report = {
            "generated_at": "2026-12-06T00:00:00Z",
            "inventory": {
                "processor": {"Name": "Example CPU"},
                "graphics": [{"Name": "Example GPU"}],
                "memory_modules": [{"CapacityBytes": 8589934592}],
                "disks": [{"Model": "Example SSD"}],
                "native_system": {"physical_memory_bytes": 17179869184},
                "collection_errors": {"audio_devices": "Provider unavailable"},
            },
            "checks": [
                {"name": "TPM", "status": "OK", "detail": "Present and ready"},
                {"name": "Secure Boot", "status": "WARNING", "detail": "Disabled"},
            ],
        }

    def test_view_models_summarize_report_without_losing_diagnostic_state(self):
        self.controller._build_view_models()
        self.assertEqual(len(self.controller.summaryCards), 4)
        self.assertEqual(self.controller.summaryCards[0]["value"], "Example CPU")
        self.assertEqual(self.controller.summaryCards[2]["value"], "16 GB")
        self.assertEqual(len(self.controller.diagnosticRows), 2)
        self.assertIn("graphics", [item["key"] for item in self.controller.hardwareCategories])


    def test_memory_falls_back_to_cim_and_module_capacity_fields(self):
        self.controller._report["inventory"]["native_system"] = {}
        self.controller._report["inventory"]["computer"] = {"TotalPhysicalMemory": 8589934592}
        self.controller._build_view_models()
        self.assertEqual(self.controller.summaryCards[2]["value"], "8 GB")

        self.controller._report["inventory"]["computer"] = {}
        self.controller._report["inventory"]["memory_modules"] = [
            {"Capacity": 8589934592},
            {"Capacity": 8589934592},
        ]
        self.controller._build_view_models()
        self.assertEqual(self.controller.summaryCards[2]["value"], "16 GB")

    def test_hardware_category_and_filter_are_applied(self):
        self.controller._build_view_models()
        self.controller.selectCategory("graphics")
        self.assertTrue(any(row["value"] == "Example GPU" for row in self.controller.hardwareRows))
        self.controller.filterHardware("missing-property")
        self.assertEqual(self.controller.hardwareRows, [])

    def test_history_uses_manufacturer_and_model_fields(self):
        self.controller._history = [{
            "generated_at": "2026-12-07T10:00:00Z",
            "computer": {"Manufacturer": "Gigabyte", "Model": "H410M S2H"},
            "processor": {"Name": "Example CPU"},
            "check_count": 12,
        }]
        self.controller._refresh_history_rows()
        self.assertEqual(self.controller.historyRows[0]["computer"], "Gigabyte H410M S2H")

    def test_history_comparison_exposes_before_and_after_values(self):
        self.controller._history = [
            {"hardware_snapshot": {"_primary_source": "windows_cim", "processor": {"Name": "CPU B"}}},
            {"hardware_snapshot": {"_primary_source": "windows_cim", "processor": {"Name": "CPU A"}}},
        ]
        self.controller.compareHistory()
        self.assertEqual(len(self.controller.comparisonRows), 1)
        row = self.controller.comparisonRows[0]
        self.assertEqual(row["category"], "processor")
        self.assertIn("CPU A", row["before"])
        self.assertIn("CPU B", row["after"])

    def test_failed_collection_is_visible_in_status_and_diagnostic_summary(self):
        self.controller._build_view_models()
        self.assertIn("1 partial sections", self.controller.reportSummary())

    def test_complete_qml_interface_loads_headlessly(self):
        self.assertTrue(validate_qml_startup())


if __name__ == "__main__":
    unittest.main()

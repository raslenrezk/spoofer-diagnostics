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
            "partitions": [{"DiskIndex": 0, "Size": 2048}],
            "audio_devices": [{"Name": "Example Audio"}],
            "usb_controllers": [{"Name": "Example USB"}],
            "monitors": [{"Name": "Example Display"}],
            "system_slots": [{"SlotDesignation": "PCIEX16"}],
            "batteries": [{"Name": "Example Battery", "EstimatedChargeRemaining": 90}],
        }

    def test_report_declares_read_only_mode(self):
        report = build_report(self.inventory)
        self.assertEqual(report["mode"], "read_only")
        self.assertEqual(report["inventory"], self.inventory)

    def test_report_schema_version_tracks_inventory_contract(self):
        report = build_report(self.inventory)
        self.assertEqual(report["schema_version"], "1.2")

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

    def test_native_evidence_appears_in_exports(self):
        inventory = {**self.inventory, "native_system": {
            "source": "win32_native",
            "logical_processor_count": 12,
            "physical_memory_bytes": 32 * 1024 ** 3,
            "volumes": [{"root": "C:\\", "total_bytes": 1000, "free_bytes": 250,
                         "available_bytes": 250}],
        }}
        report = build_report(inventory)
        text_output = render_text(report)
        html_output = render_html(report)
        self.assertIn("logical_processor_count: 12", text_output)
        self.assertIn("win32_native", html_output)
        self.assertIn("Native storage volumes", text_output)
        self.assertIn("C:\\", html_output)

    def test_missing_processor_model_is_info_not_warning(self):
        inventory = {**self.inventory, "processor": {}}
        checks = run_checks(inventory)
        item = next(check for check in checks if check["name"] == "Processor details")
        self.assertEqual(item["status"], "INFO")

    def test_unknown_graphics_status_is_info_not_ok(self):
        inventory = {**self.inventory, "graphics": [{"Name": "GPU", "Status": "Unknown"}]}
        checks = run_checks(inventory)
        item = next(check for check in checks if check["name"] == "Graphics adapter status")
        self.assertEqual(item["status"], "INFO")

    def test_native_memory_is_used_when_cim_memory_is_missing(self):
        inventory = {**self.inventory, "computer": {},
                     "native_system": {"physical_memory_bytes": 8 * 1024 ** 3}}
        checks = run_checks(inventory)
        item = next(check for check in checks if check["name"] == "Installed memory")
        self.assertEqual(item["status"], "OK")
        self.assertIn("8.0 GiB", item["detail"])

    def test_invalid_battery_percentage_is_info(self):
        inventory = {"batteries": [{"Name": "Battery", "EstimatedChargeRemaining": 140}]}
        checks = run_checks(inventory)
        item = next(check for check in checks if check["name"] == "Battery status")
        self.assertEqual(item["status"], "INFO")

    def test_tpm_secure_boot_and_storage_provider_checks(self):
        inventory = {
            "tpm": {"TpmPresent": True, "TpmReady": True, "SpecVersion": "2.0"},
            "secure_boot": True,
            "physical_disks": [{"FriendlyName": "Example SSD", "HealthStatus": "Healthy"}],
        }
        checks = run_checks(inventory)
        by_name = {item["name"]: item for item in checks}
        self.assertEqual(by_name["Trusted Platform Module"]["status"], "OK")
        self.assertEqual(by_name["UEFI Secure Boot"]["status"], "OK")
        self.assertEqual(by_name["Storage provider health"]["status"], "OK")

    def test_unavailable_platform_security_is_informational(self):
        checks = run_checks({"tpm": {}, "secure_boot": None})
        by_name = {item["name"]: item for item in checks}
        self.assertEqual(by_name["Trusted Platform Module"]["status"], "INFO")
        self.assertEqual(by_name["UEFI Secure Boot"]["status"], "INFO")

    def test_partial_collection_is_informational_and_explained(self):
        inventory = {**self.inventory, "collection_errors": {
            "audio_devices": "Access denied",
            "physical_disks": "Provider unavailable",
        }}
        checks = run_checks(inventory)
        partial = next(item for item in checks if item["name"] == "Partial inventory collection")
        method = next(item for item in checks if item["name"] == "Collection method")
        self.assertEqual(partial["status"], "INFO")
        self.assertIn("audio devices", partial["detail"])
        self.assertEqual(method["status"], "INFO")

    def test_partial_collection_details_are_exported_and_html_escaped(self):
        inventory = {**self.inventory, "collection_errors": {
            "audio_devices": "<provider unavailable>"
        }}
        report = build_report(inventory)
        self.assertIn("audio_devices: <provider unavailable>", render_text(report))
        html_output = render_html(report)
        self.assertIn("&lt;provider unavailable&gt;", html_output)
        self.assertNotIn("<provider unavailable>", html_output)

    def test_low_memory_is_warning(self):
        inventory = {**self.inventory, "computer": {"TotalPhysicalMemory": 2 * 1024 ** 3}}
        checks = run_checks(inventory)
        memory = next(item for item in checks if item["name"] == "Installed memory")
        self.assertEqual(memory["status"], "WARNING")


class ExpandedDiagnosticsTests(unittest.TestCase):
    def test_low_disk_space_is_warning(self):
        inventory = {"source": "windows_cim", "volumes": [
            {"DeviceID": "C:", "Size": 1000, "FreeSpace": 50}
        ]}
        checks = run_checks(inventory)
        disk = next(item for item in checks if item["name"] == "Storage space — C:")
        self.assertEqual(disk["status"], "WARNING")
        self.assertIn("5%", disk["detail"])

    def test_disk_health_warning_is_not_overstated(self):
        inventory = {"source": "windows_cim", "disks": [
            {"Model": "Example SSD", "Status": "Pred Fail"}
        ]}
        checks = run_checks(inventory)
        disk = next(item for item in checks if item["name"] == "Disk-reported status")
        self.assertEqual(disk["status"], "WARNING")
        self.assertIn("not a full SMART test", disk["detail"])

    def test_unknown_disk_health_is_info_not_ok(self):
        inventory = {"source": "windows_cim", "disks": [{"Model": "Example SSD"}]}
        checks = run_checks(inventory)
        disk = next(item for item in checks if item["name"] == "Disk-reported status")
        self.assertEqual(disk["status"], "INFO")

    def test_low_battery_is_warning(self):
        inventory = {"source": "windows_cim", "batteries": [
            {"Name": "Battery", "EstimatedChargeRemaining": 7, "BatteryStatus": 1}
        ]}
        checks = run_checks(inventory)
        battery = next(item for item in checks if item["name"] == "Battery status")
        self.assertEqual(battery["status"], "WARNING")

    def test_invalid_volume_values_do_not_crash(self):
        inventory = {"source": "windows_cim", "volumes": [
            {"DeviceID": "D:", "Size": 0, "FreeSpace": -1}
        ]}
        checks = run_checks(inventory)
        volume = next(item for item in checks if item["name"] == "Storage volume capacity")
        self.assertEqual(volume["status"], "INFO")


if __name__ == "__main__":
    unittest.main()

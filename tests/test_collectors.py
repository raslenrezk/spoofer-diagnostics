import unittest
from unittest.mock import patch, MagicMock

from hwdiag.collectors import _as_list, _run_powershell_json, collect_inventory, collect_portable_inventory, collect_windows_inventory


class CollectorTests(unittest.TestCase):
    def test_as_list_normalizes_single_object(self):
        self.assertEqual(_as_list({"Name": "Device"}), [{"Name": "Device"}])

    def test_as_list_filters_non_objects(self):
        self.assertEqual(_as_list([{"Name": "A"}, None, "bad"]), [{"Name": "A"}])

    def test_empty_powershell_output_returns_none(self):
        completed = MagicMock(returncode=0, stdout="  ", stderr="")
        with patch("hwdiag.collectors.shutil.which", return_value="powershell"), patch(
            "hwdiag.collectors.subprocess.run", return_value=completed
        ):
            self.assertIsNone(_run_powershell_json("Write-Output test"))

    def test_invalid_json_has_actionable_error(self):
        completed = MagicMock(returncode=0, stdout="not-json", stderr="")
        with patch("hwdiag.collectors.shutil.which", return_value="powershell"), patch(
            "hwdiag.collectors.subprocess.run", return_value=completed
        ):
            with self.assertRaisesRegex(RuntimeError, "invalid diagnostic data"):
                _run_powershell_json("Write-Output test")

    def test_native_probe_enriches_primary_windows_inventory(self):
        with patch("hwdiag.collectors.platform.system", return_value="Windows"), patch(
            "hwdiag.collectors.collect_windows_inventory", return_value={"source": "windows_cim"}
        ), patch("hwdiag.collectors.collect_native_system_facts",
                 return_value={"source": "win32_native", "logical_processor_count": 8}):
            inventory = collect_inventory()
        self.assertEqual(inventory["native_system"]["logical_processor_count"], 8)
        self.assertEqual(inventory["collection_sources"], ["win32_native", "windows_cim"])

    def test_native_probe_failure_does_not_discard_primary_inventory(self):
        with patch("hwdiag.collectors.platform.system", return_value="Windows"), patch(
            "hwdiag.collectors.collect_windows_inventory", return_value={"source": "windows_cim"}
        ), patch("hwdiag.collectors.collect_native_system_facts", side_effect=RuntimeError("probe failed")):
            inventory = collect_inventory()
        self.assertEqual(inventory["source"], "windows_cim")
        self.assertIn("native_probe_warning", inventory)

    def test_portable_inventory_has_consistent_sections(self):
        inventory = collect_portable_inventory()
        self.assertEqual(inventory["collection_errors"], {})
        for key in ("disks", "partitions", "network_adapters", "audio_devices",
                    "usb_controllers", "monitors", "system_slots", "volumes",
                    "device_issues", "batteries", "processors", "physical_disks"):
            self.assertEqual(inventory[key], [])

    def test_windows_inventory_normalizes_expanded_sections(self):
        payload = {
            "operating_system": {"Caption": "Windows"},
            "processor": {"Name": "Example CPU", "L3CacheSize": 32},
            "processors": [{"Name": "Example CPU"}, {"Name": "Second CPU"}],
            "physical_disks": {"FriendlyName": "Example SSD", "HealthStatus": "Healthy"},
            "tpm": {"TpmPresent": True, "TpmReady": True, "SpecVersion": "2.0"},
            "secure_boot": True,
            "collection_errors": {"audio_devices": "Access denied"},
            "partitions": {"DiskIndex": 0, "Size": 1024},
            "audio_devices": {"Name": "Audio"},
            "usb_controllers": [{"Name": "USB"}, None],
            "monitors": {"Name": "Display"},
            "system_slots": None,
        }
        with patch("hwdiag.collectors._run_powershell_json", return_value=payload):
            inventory = collect_windows_inventory()
        self.assertEqual(inventory["processor"]["L3CacheSize"], 32)
        self.assertEqual(len(inventory["processors"]), 2)
        self.assertEqual(inventory["physical_disks"][0]["HealthStatus"], "Healthy")
        self.assertTrue(inventory["tpm"]["TpmReady"])
        self.assertTrue(inventory["secure_boot"])
        self.assertEqual(inventory["collection_errors"], {"audio_devices": "Access denied"})
        self.assertEqual(inventory["partitions"], [{"DiskIndex": 0, "Size": 1024}])
        self.assertEqual(inventory["audio_devices"], [{"Name": "Audio"}])
        self.assertEqual(inventory["usb_controllers"], [{"Name": "USB"}])
        self.assertEqual(inventory["monitors"], [{"Name": "Display"}])
        self.assertEqual(inventory["system_slots"], [])

    def test_windows_query_does_not_select_persistent_identifiers(self):
        with patch("hwdiag.collectors._run_powershell_json") as run_query:
            run_query.return_value = {"operating_system": {"Caption": "Windows"}}
            collect_windows_inventory()
        query = run_query.call_args.args[0].lower()
        self.assertIn("function get-cimsafe", query)
        self.assertIn("collection_errors = $sectionerrors", query)
        for forbidden in ("serialnumber", "uuid", "macaddress", "pnpdeviceid", "processorid", "systemserialnumber", "productserialnumber"):
            self.assertNotIn(forbidden, query)


if __name__ == "__main__":
    unittest.main()

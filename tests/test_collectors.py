import unittest
from unittest.mock import patch, MagicMock

from hwdiag.collectors import _as_list, _run_powershell_json, collect_portable_inventory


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

    def test_portable_inventory_has_consistent_sections(self):
        inventory = collect_portable_inventory()
        for key in ("disks", "volumes", "device_issues", "batteries"):
            self.assertEqual(inventory[key], [])


if __name__ == "__main__":
    unittest.main()

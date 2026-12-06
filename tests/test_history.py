import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from hwdiag import history


class HistoryTests(unittest.TestCase):
    def test_missing_history_is_empty(self):
        with tempfile.TemporaryDirectory() as folder:
            target = Path(folder) / "history.json"
            with patch.object(history, "HISTORY_FILE", target):
                self.assertEqual(history.load_history(), [])

    def test_corrupt_history_is_preserved_before_new_scan(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            target = root / "history.json"
            target.write_text("{broken", encoding="utf-8")
            with patch.object(history, "APP_DIR", root), patch.object(history, "HISTORY_FILE", target):
                history.save_scan({"inventory": {}, "checks": []})
                backups = list(root.glob("history.corrupt-*.json"))
                self.assertEqual(len(backups), 1)
                self.assertEqual(backups[0].read_text(encoding="utf-8"), "{broken")
                self.assertEqual(len(history.load_history()), 1)

    def test_scan_saves_privacy_safe_hardware_snapshot(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            target = root / "history.json"
            report = {"inventory": {
                "processor": {"Name": "CPU"},
                "native_system": {"logical_processor_count": 8},
                "collection_errors": {"graphics": "Access denied"},
                "secret_unexpected_field": "not whitelisted",
            }, "checks": []}
            with patch.object(history, "APP_DIR", root), patch.object(history, "HISTORY_FILE", target):
                history.save_scan(report)
                saved = history.load_history()[0]
            self.assertEqual(saved["hardware_snapshot"]["processor"]["Name"], "CPU")
            self.assertEqual(saved["hardware_snapshot"]["collection_errors"], {"graphics": "Access denied"})
            self.assertNotIn("secret_unexpected_field", saved["hardware_snapshot"])

    def test_snapshot_comparison_reports_changed_categories(self):
        older = {"processor": {"Name": "CPU A"}, "graphics": [{"Name": "GPU A"}]}
        newer = {"processor": {"Name": "CPU B"}, "graphics": [{"Name": "GPU A"}]}
        changes = history.compare_hardware_snapshots(older, newer)
        self.assertEqual([item["category"] for item in changes], ["processor"])
        self.assertEqual(changes[0]["before"], {"Name": "CPU A"})
        self.assertEqual(changes[0]["after"], {"Name": "CPU B"})

    def test_snapshot_comparison_ignores_uncollected_sections(self):
        older = {"_primary_source": "windows_cim", "processor": {"Name": "CPU"}}
        newer = {"_primary_source": "windows_cim"}
        self.assertEqual(history.compare_hardware_snapshots(older, newer), [])

    def test_partial_collection_is_not_reported_as_hardware_removal(self):
        older = {
            "_primary_source": "windows_cim",
            "graphics": [{"Name": "Example GPU"}],
            "processor": {"Name": "Example CPU"},
        }
        newer = {
            "_primary_source": "windows_cim",
            "graphics": [],
            "processor": {"Name": "Example CPU"},
            "collection_errors": {"graphics": "Access denied"},
        }
        changes = history.compare_hardware_snapshots(older, newer)
        self.assertEqual([item["category"] for item in changes], ["collection_availability"])
        self.assertEqual(changes[0]["before"], {})
        self.assertEqual(changes[0]["after"], {"graphics": "Access denied"})

    def test_other_sections_are_still_compared_when_one_section_fails(self):
        older = {
            "_primary_source": "windows_cim",
            "graphics": [{"Name": "Example GPU"}],
            "disks": [{"Model": "Disk A"}],
        }
        newer = {
            "_primary_source": "windows_cim",
            "graphics": [],
            "disks": [{"Model": "Disk B"}],
            "collection_errors": {"graphics": "Provider unavailable"},
        }
        changes = history.compare_hardware_snapshots(older, newer)
        self.assertEqual([item["category"] for item in changes],
                         ["disks", "collection_availability"])
        self.assertEqual(changes[0]["before"], [{"Model": "Disk A"}])
        self.assertEqual(changes[0]["after"], [{"Model": "Disk B"}])

    def test_snapshot_comparison_does_not_mix_collector_sources(self):
        older = {"_primary_source": "windows_cim", "processor": {"Name": "CPU A"}}
        newer = {"_primary_source": "python_platform", "processor": {"Name": "CPU B"}}
        changes = history.compare_hardware_snapshots(older, newer)
        self.assertEqual(changes, [{
            "category": "collection_source",
            "before": "windows_cim",
            "after": "python_platform",
        }])

    def test_history_retention_is_bounded(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            target = root / "history.json"
            target.write_text(json.dumps([{"generated_at": str(i)} for i in range(40)]), encoding="utf-8")
            with patch.object(history, "APP_DIR", root), patch.object(history, "HISTORY_FILE", target):
                history.save_scan({"inventory": {}, "checks": []})
                saved = history.load_history()
                self.assertEqual(len(saved), history.MAX_HISTORY)
                self.assertEqual(saved[0]["check_count"], 0)


if __name__ == "__main__":
    unittest.main()

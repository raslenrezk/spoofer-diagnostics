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

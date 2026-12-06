import json
import unittest
from hwdiag.native_bridge import parse_native_document

class NativeDocumentTests(unittest.TestCase):
    def valid_document(self):
        return {"schema_version": 1, "source": "win32_native", "architecture": 9,
                "logical_processor_count": 8, "page_size_bytes": 4096,
                "physical_memory_bytes": 16 * 1024**3,
                "available_physical_memory_bytes": 8 * 1024**3,
                "volumes": [{"root": "C:\\", "total_bytes": 500 * 1024**3,
                             "free_bytes": 100 * 1024**3, "available_bytes": 100 * 1024**3}]}
    def test_parses_supported_schema(self):
        result = parse_native_document(json.dumps(self.valid_document()))
        self.assertEqual(result["logical_processor_count"], 8)
        self.assertEqual(result["volumes"][0]["root"], "C:\\")
    def test_rejects_unexpected_identifier_fields(self):
        data = self.valid_document()
        data["serial_number"] = "must-not-be-returned"
        with self.assertRaisesRegex(ValueError, "unsupported schema"):
            parse_native_document(json.dumps(data))
    def test_rejects_invalid_memory_relationship(self):
        data = self.valid_document()
        data["available_physical_memory_bytes"] = data["physical_memory_bytes"] + 1
        with self.assertRaisesRegex(ValueError, "exceeds"):
            parse_native_document(json.dumps(data))
    def test_rejects_inconsistent_volume_capacity(self):
        data = self.valid_document()
        data["volumes"][0]["free_bytes"] = data["volumes"][0]["total_bytes"] + 1
        with self.assertRaisesRegex(ValueError, "inconsistent"):
            parse_native_document(json.dumps(data))
    def test_rejects_bool_as_integer(self):
        data = self.valid_document()
        data["logical_processor_count"] = True
        with self.assertRaisesRegex(ValueError, "logical_processor_count"):
            parse_native_document(json.dumps(data))

if __name__ == "__main__":
    unittest.main()

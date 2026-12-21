import unittest
from runtime.preflight import assess

class TestBinding(unittest.TestCase):
    def test_adapter_only_is_not_runtime_ready(self):
        r = assess({"requires": ["optical_trademark", "continuous_mp4"]})
        self.assertEqual(r["state"], "ADAPTER_ONLY")
        self.assertFalse(r["execution_ready"])
    def test_native_missing(self):
        self.assertEqual(assess({"requires": ["native_environment"]})["state"], "BLOCKED")
    def test_external_unverified(self):
        r = assess({"requires": ["native_environment"], "bindings": {"native_environment":
            {"provider": "example", "entrypoint": "example", "evidence": "example"}}})
        self.assertEqual(r["state"], "DECLARED_UNVERIFIED")
        self.assertFalse(r["execution_ready"])
    def test_incomplete_binding(self):
        r = assess({"requires": ["character_motion"], "bindings": {"character_motion": {"provider": "example"}}})
        self.assertEqual(r["state"], "BLOCKED")
    def test_unknown(self):
        self.assertEqual(assess({"requires": ["mystery"]})["capabilities"]["mystery"], "BLOCKED_UNKNOWN")
    def test_invalid_declarations(self):
        for invalid in ({"requires":[]}, {"requires":["optical_trademark"]*2},
                        {"requires":["optical_trademark"], "bindings":{"unused":{}}}):
            with self.subTest(invalid=invalid), self.assertRaises(ValueError):
                assess(invalid)

if __name__ == "__main__":
    unittest.main()

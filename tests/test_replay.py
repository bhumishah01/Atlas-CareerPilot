import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "replay"))

from build_replay import HTML_TEMPLATE, build_data


class ReplayTests(unittest.TestCase):
    def test_fixture_data_has_required_shape(self):
        data = build_data(ROOT, fixtures=True)
        self.assertTrue(data["meta"]["sample"])
        self.assertGreaterEqual(len(data["queries"]), 5)
        self.assertIn("docs", data)

    def test_embedded_data_escapes_script_closer(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            (root / "docs").mkdir()
            (root / "docs" / "a.txt").write_text("policy", encoding="utf-8")
            (root / "results.json").write_text(json.dumps([{
                "query": "test", "answer": "<script>alert(1)</script>",
                "source": "none", "confidence_or_reasoning": "safe"
            }]), encoding="utf-8")
            data = build_data(root)
            encoded = json.dumps(data).replace("</", "<\\/")
            html = HTML_TEMPLATE.replace("__TITLE__", "Test").replace("__DATA__", encoded)
            self.assertIn("<\\/script>", html)
            self.assertNotIn("<script>alert(1)</script>", html)


if __name__ == "__main__":
    unittest.main()

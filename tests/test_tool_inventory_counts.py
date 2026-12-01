"""docs/TOOL_COMPATIBILITY.md: the summary counts must match the inventory table."""

import importlib.util
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "tool_survey" / "inventory_counts.py"


def load_script():
    spec = importlib.util.spec_from_file_location("inventory_counts", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class ToolInventoryCountTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.counts = load_script()
        cls.text = (ROOT / "docs" / "TOOL_COMPATIBILITY.md").read_text(encoding="utf-8")

    def test_summary_matches_inventory(self):
        documented = [(r[0], int(r[1])) for r in self.counts.table_rows(self.text, self.counts.SUMMARY)]
        self.assertEqual(documented, self.counts.compute(self.text))

    def test_each_tool_listed_once(self):
        tools = [row[0] for row in self.counts.table_rows(self.text, self.counts.INVENTORY)]
        self.assertEqual(len(tools), len(set(tools)))

    def test_failed_tools_add_up(self):
        values = dict(self.counts.compute(self.text))
        failed = values["Failed (all kinds)"]
        self.assertEqual(failed, values["Failed: fails"] + values["Failed: exit-0 failure"]
                         + values["Failed: silent wrong output"])
        self.assertEqual(failed, sum(values[k] for k in (
            "Failing tools with an accepted upstream change", "Failing tools with an open issue or PR",
            "Failing tools whose upstream declined", "Failing only via htslib faidx",
            "Failing tools not contacted")))


if __name__ == "__main__":
    unittest.main()

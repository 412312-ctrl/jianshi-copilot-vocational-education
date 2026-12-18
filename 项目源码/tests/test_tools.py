import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import tools


class TestTools(unittest.TestCase):
    def test_retrieve_tool(self):
        out = tools.execute("retrieve_teaching_kb", {"topic": "BOPPPS教学设计"})
        self.assertIn("职教课标", out)

    def test_safety_tool(self):
        out = tools.execute("check_training_safety", {"materials": "酒精灯 明火"})
        self.assertIn("实训安全", out)

    def test_unknown_tool(self):
        out = tools.execute("nope", {})
        self.assertIn("未知工具", out)

    def test_schemas_registered(self):
        names = [t["function"]["name"] for t in tools.TOOL_SCHEMAS]
        self.assertIn("retrieve_teaching_kb", names)
        self.assertIn("check_training_safety", names)


if __name__ == "__main__":
    unittest.main()

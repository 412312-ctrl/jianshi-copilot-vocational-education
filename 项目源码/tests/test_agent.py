import os
import sys
import unittest
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import agent
import llm


class TestAgent(unittest.TestCase):
    def setUp(self):
        self._orig = llm.HAS_KEY
        llm.HAS_KEY = False  # 强制走演示分支，测试不依赖外部 API

    def tearDown(self):
        llm.HAS_KEY = self._orig

    def test_design_demo(self):
        data = {
            "stage": "高职",
            "topic": "标志设计",
            "goal": "能独立完成一个标志设计草案",
            "duration": "2课时",
            "materials": "设计软件，避免版权风险素材",
        }
        res = agent.run("design", data)
        self.assertTrue(res["demo"])
        self.assertIn("BOPPPS 教学设计", res["result"])
        actions = [s for s in res["trace"] if s["type"] == "action"]
        self.assertTrue(any(a["tool"] == "retrieve_teaching_kb" for a in actions))
        self.assertTrue(any(a["tool"] == "check_training_safety" for a in actions))

    def test_audit_demo_unmeasurable_goal(self):
        res = agent.run(
            "audit",
            {"content": "通过本节课学习，让学生了解BOPPPS教学模式，掌握教学设计的方法。"},
        )
        self.assertIn("审核结果", res["result"])
        self.assertIn("不可测量", res["result"])
        self.assertTrue(res["trace"])

    def test_rubric_demo(self):
        res = agent.run(
            "rubric",
            {"stage": "高职", "topic": "标志设计", "goal": "能按规范完成设计作品"},
        )
        self.assertTrue(res["demo"])
        self.assertIn("技能考核量规", res["result"])
        self.assertIn("实训任务单", res["result"])
        self.assertTrue(any(a["tool"] == "retrieve_teaching_kb" for a in res["trace"] if a["type"] == "action"))

    def test_diagnose_demo(self):
        res = agent.run(
            "diagnose",
            {"stage": "高职", "topic": "标志设计", "errors": "学生说照着教程做出来了，换个主题就不会"},
        )
        self.assertTrue(res["demo"])
        self.assertIn("诊断题", res["result"])
        self.assertIn("课标/标准依据", res["result"])

    def test_unknown_task_raises(self):
        with self.assertRaises(ValueError):
            agent.run("nope", {})


class TestAgentRealToolCalls(unittest.TestCase):
    """验证真实 function calling 分支构造的回传消息满足 OpenAI 规范。"""

    def test_tool_call_roundtrip_carries_ids(self):
        with mock.patch.object(agent.llm, "HAS_KEY", True), \
             mock.patch.object(agent.llm, "chat") as chat:
            chat.side_effect = [
                {
                    "role": "assistant",
                    "content": "我先检索职教课标依据。",
                    "tool_calls": [
                        {
                            "id": "call_abc123",
                            "name": "retrieve_teaching_kb",
                            "arguments": {
                                "topic": "BOPPPS教学设计",
                                "stage": "高职",
                                "goal": "能设计一堂课",
                            },
                        }
                    ],
                },
                {"role": "assistant", "content": "最终教学设计……"},
            ]

            res = agent._run_real("sys", "user input", "BOPPPS", "材料")
            self.assertFalse(res["demo"])
            self.assertEqual(res["result"], "最终教学设计……")

            messages = chat.call_args_list[1].args[0]
            assistant_tc = [
                m for m in messages
                if m.get("role") == "assistant" and m.get("tool_calls")
            ]
            self.assertEqual(len(assistant_tc), 1)
            tc = assistant_tc[0]["tool_calls"][0]
            self.assertEqual(tc["id"], "call_abc123")
            self.assertEqual(tc["type"], "function")

            tool_msgs = [m for m in messages if m.get("role") == "tool"]
            self.assertEqual(len(tool_msgs), 1)
            self.assertEqual(tool_msgs[0]["tool_call_id"], "call_abc123")


if __name__ == "__main__":
    unittest.main()

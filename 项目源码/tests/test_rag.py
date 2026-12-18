import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import rag


class TestRag(unittest.TestCase):
    def test_retrieve_hits_boppps(self):
        hits = rag.retrieve("高职 BOPPPS 教学设计")
        self.assertTrue(hits, "应检索到相关职教教学法片段")
        self.assertEqual(hits[0]["id"], "boppps-model")
        self.assertIn("BOPPPS", hits[0]["matched_keywords"])

    def test_retrieve_returns_list(self):
        hits = rag.retrieve("zzz 不存在的主题 123")
        self.assertIsInstance(hits, list)

    def test_retrieve_stage_boost(self):
        hits = rag.retrieve("实训 安全 规范")
        self.assertTrue(any(h["id"] == "safety-lab" for h in hits))

    def test_check_safety_open_flame(self):
        hits = rag.check_safety("使用酒精灯加热")
        self.assertTrue(any("明火" in h["label"] for h in hits))

    def test_check_safety_safe(self):
        hits = rag.check_safety("用普通纸张记录设计草图")
        self.assertEqual(hits, [])

    def test_check_safety_negation(self):
        # "避免明火" 应视为已规避，而非存在风险。
        hits = rag.check_safety("实训材料，避免明火")
        self.assertFalse(any("明火" in h["label"] for h in hits))

    def test_check_safety_returns_substitute(self):
        hits = rag.check_safety("使用 220V 市电插座做学生实训")
        self.assertTrue(any("用电" in h["label"] for h in hits))
        electric = [h for h in hits if "用电" in h["label"]][0]
        self.assertTrue(electric["substitute"], "安全规则应带替代方案")


if __name__ == "__main__":
    unittest.main()

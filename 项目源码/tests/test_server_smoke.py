import json
import os
import sys
import threading
import time
import unittest
import urllib.request
from http.server import ThreadingHTTPServer

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import app as appmod
import config

BASE = "http://127.0.0.1:8099"


class TestServerSmoke(unittest.TestCase):
    server = None

    @classmethod
    def setUpClass(cls):
        config.HOST = "127.0.0.1"
        config.PORT = 8099
        cls.server = ThreadingHTTPServer((config.HOST, config.PORT), appmod.Handler)
        threading.Thread(target=cls.server.serve_forever, daemon=True).start()
        time.sleep(0.3)

    @classmethod
    def tearDownClass(cls):
        if cls.server:
            cls.server.shutdown()
            cls.server.server_close()

    def _post(self, path, payload):
        """POST 并解析 SSE 流，返回 done 事件的 JSON 负载。"""
        req = urllib.request.Request(
            BASE + path,
            data=json.dumps(payload).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=30) as r:
            body = r.read().decode("utf-8")
        done = None
        for block in body.split("\n\n"):
            for line in block.splitlines():
                if not line.startswith("data:"):
                    continue
                data = line[len("data:"):].strip()
                try:
                    obj = json.loads(data)
                except json.JSONDecodeError:
                    continue
                if obj.get("type") == "done":
                    done = obj
        return done

    def test_status(self):
        with urllib.request.urlopen(BASE + "/api/status") as r:
            d = json.loads(r.read().decode("utf-8"))
        self.assertIn("demo", d)
        self.assertIn("职教", d.get("product", ""))

    def test_design(self):
        d = self._post(
            "/api/design",
            {
                "stage": "高职",
                "topic": "标志设计",
                "goal": "能独立完成一个标志设计草案",
                "duration": "2课时",
                "materials": "设计软件",
            },
        )
        self.assertIn("result", d)
        self.assertIn("trace", d)
        self.assertIn("retrieved", d)
        self.assertTrue(d["demo"])

    def test_audit(self):
        d = self._post(
            "/api/audit",
            {"content": "让学生了解BOPPPS，掌握教学设计的方法。"},
        )
        self.assertIn("审核结果", d["result"])

    def test_rubric(self):
        d = self._post(
            "/api/rubric",
            {"stage": "高职", "topic": "标志设计", "goal": "能按规范完成作品"},
        )
        self.assertIn("技能考核量规", d["result"])
        self.assertTrue(d["demo"])

    def test_diagnose(self):
        d = self._post(
            "/api/diagnose",
            {"stage": "高职", "topic": "标志设计", "errors": "照着教程会，换主题就不会"},
        )
        self.assertIn("诊断题", d["result"])
        self.assertTrue(d["demo"])

    def test_safety_substitute_in_result(self):
        d = self._post(
            "/api/design",
            {
                "stage": "高职",
                "topic": "电路实训",
                "goal": "能连接简单电路",
                "duration": "2课时",
                "materials": "使用 220V 市电插座做实训",
            },
        )
        # 安全工具应命中用电安全并带替代方案
        self.assertTrue(any(s.get("substitute") for s in d["safety"]))

    def test_index(self):
        with urllib.request.urlopen(BASE + "/") as r:
            self.assertEqual(r.status, 200)
            self.assertIn("匠师 Copilot", r.read().decode("utf-8"))

    def test_intro(self):
        with urllib.request.urlopen(BASE + "/intro.html") as r:
            self.assertEqual(r.status, 200)
            self.assertIn("职教", r.read().decode("utf-8"))


if __name__ == "__main__":
    unittest.main()

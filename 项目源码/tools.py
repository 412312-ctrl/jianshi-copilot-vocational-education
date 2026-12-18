"""工具层：Agent 在 ReAct 循环中可调用的函数及其 schema。

两个核心工具，对应本产品的两大差异化能力：
- retrieve_teaching_kb：从职教知识库检索专业教学标准要点、BOPPPS/任务驱动等教学法与常见误区。
- check_training_safety：检查实训材料/步骤中的安全风险（机械、用电、化学品等）。

新增工具时，只需在 TOOL_REGISTRY 注册函数并在 TOOL_SCHEMAS 补充 schema，
agent 即可自动发现并调用，无需改动编排逻辑。
"""

from __future__ import annotations

import rag

TOOL_REGISTRY: dict[str, callable] = {}


def register(name: str):
    def deco(fn: callable) -> callable:
        TOOL_REGISTRY[name] = fn
        return fn

    return deco


@register("retrieve_teaching_kb")
def retrieve_teaching_kb(stage: str = "", topic: str = "", goal: str = "") -> str:
    """从职教知识库检索与学段/主题相关的教学标准、教学法与常见误区。"""
    query = f"{stage} {topic} {goal}"
    hits = rag.retrieve(query, top_k=4)
    if not hits:
        return "（职教知识库未检索到高度相关片段，请基于通用职教常识谨慎生成，并标注不确定性。）"

    lines = ["【检索到的职教课标 / 教学法参考】"]
    for i, h in enumerate(hits, 1):
        lines.append(
            f"({i}) 主题：{h['topic']}（适用学段：{', '.join(h['grades'])}；"
            f"匹配关键词：{', '.join(h['matched_keywords'])}）"
        )
        lines.append(f"    要点：{h['content']}")
        if h.get("standard_ref"):
            lines.append(f"    依据：{h['standard_ref']}")
        if h["misconceptions"]:
            lines.append("    常见误区：" + "；".join(h["misconceptions"]))
    return "\n".join(lines)


@register("check_training_safety")
def check_training_safety(materials: str = "", plan_text: str = "") -> str:
    """检查实训材料与步骤中的安全风险，返回命中规则与处置建议。"""
    text = f"{materials} {plan_text}"
    hits = rag.check_safety(text)
    if not hits:
        return "（实训安全规则库未检出明显风险，仍建议教师现场评估。）"

    level_label = {"high": "高", "medium": "中", "low": "低"}
    lines = ["【实训安全检查结果】"]
    for h in hits:
        lines.append(f"[{level_label.get(h['level'], h['level'])}危] {h['label']}")
        lines.append(f"    建议：{h['advice']}")
        if h.get("substitute"):
            lines.append(f"    替代方案：{h['substitute']}")
    return "\n".join(lines)


TOOL_SCHEMAS: list[dict] = [
    {
        "type": "function",
        "function": {
            "name": "retrieve_teaching_kb",
            "description": "从职教知识库检索与学段/主题相关的专业教学标准、BOPPPS/任务驱动等教学法要点与常见误区。"
            "生成或审核教学设计前应先调用，以保证内容有据可依。",
            "parameters": {
                "type": "object",
                "properties": {
                    "stage": {"type": "string", "description": "学段，如 高职、中职、大专"},
                    "topic": {"type": "string", "description": "教学主题，如 BOPPPS教学设计、技能考核量规"},
                    "goal": {"type": "string", "description": "教学目标或待审核文本片段"},
                },
                "required": ["topic"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "check_training_safety",
            "description": "检查实训材料与步骤中的安全风险（机械、用电、化学品、考核公平性等），返回风险等级与处置建议。"
            "设计涉及动手操作或考核的方案时应调用。",
            "parameters": {
                "type": "object",
                "properties": {
                    "materials": {"type": "string", "description": "拟使用的材料/设备列表"},
                    "plan_text": {"type": "string", "description": "实训步骤或方案文本"},
                },
                "required": [],
            },
        },
    },
]


def execute(name: str, arguments: dict) -> str:
    """执行指定工具，返回观察结果字符串。"""
    fn = TOOL_REGISTRY.get(name)
    if fn is None:
        return f"（未知工具：{name}）"
    try:
        return fn(**arguments)
    except TypeError:
        return f"（工具 {name} 参数错误：{arguments}）"

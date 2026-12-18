"""RAG 检索模块：基于关键词 + 学段匹配的稀疏检索。

设计取舍：使用稀疏（词法）检索而非向量检索，目的是在无 embedding 服务的
情况下也能完全离线运行，且检索结果对用户透明、可追溯——这比"黑盒向量"
更适合面试演示与教学信任。后续如需更强语义匹配，可在 RETRIEVER 处替换为
向量检索实现，对外接口保持不变。

知识库内容：职教专业教学标准要点 + BOPPPS 教学模式 + 任务驱动 + 课程思政。
"""

from __future__ import annotations

import json
from pathlib import Path

KB_DIR = Path(__file__).resolve().parent / "kb"

# 学段/关键词标记（职教场景：中职/高职/大专/本科）
_STAGE_TOKENS = {
    "中职", "高职", "大专", "本科", "职教", "职业", "学院", "专科",
}

# 否定语境词：当其紧邻安全关键词出现时，视为"已规避风险"而非"存在风险"。
_NEGATIONS = ["避免", "不用", "禁止", "无", "没有", "不", "未", "已佩戴", "已防护"]


def _load_json(name: str):
    path = KB_DIR / name
    with path.open(encoding="utf-8") as fh:
        return json.load(fh)


def _load_curriculum():
    data = _load_json("curriculum.json")
    return data["entries"]


def _load_safety():
    data = _load_json("safety.json")
    return data["rules"]


CURRICULUM = _load_curriculum()
SAFETY_RULES = _load_safety()


def _extract_stages(text: str) -> set[str]:
    """从查询中识别学段标记（用于轻微加权，非硬性过滤）。"""
    return {tok for tok in _STAGE_TOKENS if tok in text}


def retrieve(query: str, top_k: int = 4) -> list[dict]:
    """在职教知识库中检索与查询最相关的片段。

    返回列表，每项含 id / topic / grades / core_concept / standard_ref /
    content / misconceptions / matched_keywords，按相关度降序。
    matched_keywords 用于前端透明展示"为什么检索到这段"。
    """
    stages = _extract_stages(query)
    scored: list[tuple[int, dict, list[str]]] = []

    for entry in CURRICULUM:
        score = 0
        matched: list[str] = []
        for kw in entry["keywords"]:
            if kw and kw in query:
                score += 2
                matched.append(kw)
        if entry["topic"] in query:
            score += 3
        if stages and stages & set(entry["grades"]):
            score += 1

        if score > 0:
            scored.append((score, entry, matched))

    scored.sort(key=lambda x: x[0], reverse=True)
    top = scored[:top_k]

    return [
        {
            "id": entry["id"],
            "topic": entry["topic"],
            "grades": entry["grades"],
            "core_concept": entry.get("core_concept", ""),
            "standard_ref": entry.get("standard_ref", ""),
            "crosscutting": entry.get("crosscutting", ""),
            "competency": entry.get("competency", ""),
            "content": entry["summary"],
            "misconceptions": entry.get("common_misconceptions", []),
            "matched_keywords": matched,
        }
        for _, entry, matched in top
    ]


def check_safety(text: str) -> list[dict]:
    """根据实训安全规则库匹配实训文本中的风险点。

    返回命中规则（按等级 high > medium > low 排序），每项含
    level / label / advice / substitute，供 Agent 生成安全提示或前端展示。
    """
    level_rank = {"high": 0, "medium": 1, "low": 2}
    hits: list[tuple[int, dict]] = []

    for rule in SAFETY_RULES:
        matched = False
        for kw in rule["keywords"]:
            if not kw or kw not in text:
                continue
            # 否定语境跳过：如"避免明火""禁止用火"应视为已规避。
            idx = text.index(kw)
            before = text[max(0, idx - 3):idx]
            if any(neg in before for neg in _NEGATIONS):
                continue
            matched = True
            break
        if matched:
            hits.append((level_rank.get(rule["level"], 9), rule))

    hits.sort(key=lambda x: x[0])
    return [
        {
            "level": rule["level"],
            "label": rule["label"],
            "advice": rule["advice"],
            "substitute": rule.get("substitute", ""),
        }
        for _, rule in hits
    ]

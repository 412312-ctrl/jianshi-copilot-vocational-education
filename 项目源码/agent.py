"""Agent 编排器：ReAct 风格的工具调用循环。

两条执行分支：
- 有 API Key：真实 function calling，模型自主决定调用哪些工具，循环最多
  AGENT_MAX_ITERATIONS 次后产出最终答案。
- 无 API Key：确定性演示分支，但 retrieve_teaching_kb / check_training_safety
  仍是真实调用（RAG 与安全检查不依赖模型），仅"最终作答"用模板合成，
  保证离线也能完整演示 Agent + RAG 流程。

对外统一返回 {"trace", "retrieved", "safety", "result", "demo"}，
前端据此透明展示"推理轨迹 + 检索来源 + 安全提示 + 最终结果"。
"""

from __future__ import annotations

import json

import config
import llm
import rag
import tools
from prompts import (
    AUDIT_SYSTEM,
    DESIGN_SYSTEM,
    DIAGNOSE_SYSTEM,
    RUBRIC_SYSTEM,
    build_audit_user_prompt,
    build_design_user_prompt,
    build_diagnose_user_prompt,
    build_rubric_user_prompt,
)


def run(task: str, data: dict) -> dict:
    if task == "design":
        system = DESIGN_SYSTEM
        user = build_design_user_prompt(data)
        query = f"{data.get('stage','')} {data.get('topic','')} {data.get('goal','')}"
        text = f"{data.get('materials','')} {data.get('goal','')}"
    elif task == "audit":
        system = AUDIT_SYSTEM
        user = build_audit_user_prompt(data)
        query = data.get("content", "")
        text = data.get("content", "")
    elif task == "rubric":
        system = RUBRIC_SYSTEM
        user = build_rubric_user_prompt(data)
        query = f"{data.get('stage','')} {data.get('topic','')} {data.get('goal','')} {data.get('plan','')}"
        text = f"{data.get('plan','')} {data.get('goal','')}"
    elif task == "diagnose":
        system = DIAGNOSE_SYSTEM
        user = build_diagnose_user_prompt(data)
        query = f"{data.get('stage','')} {data.get('topic','')} {data.get('errors','')}"
        text = data.get("errors", "") or data.get("content", "")
    else:
        raise ValueError(f"未知任务类型：{task}")

    if llm.HAS_KEY:
        return _run_real(system, user, query, text)
    return _run_demo(task, data, query, text)


def _run_real(system: str, user: str, query: str, text: str) -> dict:
    messages = [
        {"role": "system", "content": system},
        {"role": "user", "content": user},
    ]
    trace: list[dict] = []
    retrieved = rag.retrieve(query)
    safety = rag.check_safety(text)

    offered_tools = tools.TOOL_SCHEMAS
    for _ in range(config.AGENT_MAX_ITERATIONS):
        resp = llm.chat(messages, tools=offered_tools)

        if resp.get("tool_calls"):
            if resp.get("content"):
                trace.append({"type": "thought", "text": resp["content"]})
            messages.append(
                {
                    "role": "assistant",
                    "content": resp.get("content"),
                    "tool_calls": [
                        {
                            "id": tc["id"],
                            "type": "function",
                            "function": {
                                "name": tc["name"],
                                "arguments": json.dumps(
                                    tc["arguments"], ensure_ascii=False
                                ),
                            },
                        }
                        for tc in resp["tool_calls"]
                    ],
                }
            )
            for tc in resp["tool_calls"]:
                obs = tools.execute(tc["name"], tc["arguments"])
                trace.append(
                    {"type": "action", "tool": tc["name"], "args": tc["arguments"]}
                )
                trace.append({"type": "observation", "text": obs})
                messages.append(
                    {
                        "role": "tool",
                        "tool_call_id": tc["id"],
                        "name": tc["name"],
                        "content": obs,
                    }
                )
            offered_tools = None  # 已使用工具，后续不再提供，迫使模型直接综合作答
            continue

        result = resp["content"]
        trace.append({"type": "final", "text": result})
        return {
            "trace": trace,
            "retrieved": retrieved,
            "safety": safety,
            "result": result,
            "demo": False,
        }

    return {
        "trace": trace,
        "retrieved": retrieved,
        "safety": safety,
        "result": "（模型在限定步数内未给出最终答案，请重试或简化需求。）",
        "demo": False,
    }


def _run_demo(task: str, data: dict, query: str, text: str) -> dict:
    retrieved = rag.retrieve(query)
    safety = rag.check_safety(text)
    trace: list[dict] = []

    trace.append(
        {"type": "thought", "text": "规划：先检索职教课标与教学法依据，再评估实训安全，最后综合作答。"}
    )

    kb_args = {
        "stage": data.get("stage", ""),
        "topic": data.get("topic", ""),
        "goal": data.get("goal", ""),
    }
    obs = tools.execute("retrieve_teaching_kb", kb_args)
    trace.append({"type": "action", "tool": "retrieve_teaching_kb", "args": kb_args})
    trace.append({"type": "observation", "text": obs})

    safety_args = {"materials": data.get("materials", ""), "plan_text": text}
    safety_obs = tools.execute("check_training_safety", safety_args)
    trace.append({"type": "action", "tool": "check_training_safety", "args": safety_args})
    trace.append({"type": "observation", "text": safety_obs})

    trace.append({"type": "thought", "text": "综合检索证据与安全评估，按职教方法论生成最终结果。"})

    if task == "design":
        result = _demo_design(data, retrieved, safety)
    elif task == "audit":
        result = _demo_audit(data, retrieved, safety)
    elif task == "rubric":
        result = _demo_rubric(data, retrieved, safety)
    else:
        result = _demo_diagnose(data, retrieved, safety)

    trace.append({"type": "final", "text": result})
    return {
        "trace": trace,
        "retrieved": retrieved,
        "safety": safety,
        "result": result,
        "demo": True,
    }


def _fmt_safety(safety: list[dict]) -> str:
    if not safety:
        return "本方案建议使用常规实训材料，风险较低；仍建议教师现场评估。"
    label = {"high": "高", "medium": "中", "low": "低"}
    return "；".join(
        f"[{label.get(s['level'])}危]{s['label']}：{s['advice']}" for s in safety
    )


def _fmt_basis(retrieved: list[dict]) -> str:
    if not retrieved:
        return "依据：通用职教教学法（未检索到对应标准条目）"
    return "；".join(
        f"{r['topic']}—{r['standard_ref']}" for r in retrieved[:2]
    )


def _demo_design(data: dict, retrieved: list[dict], safety: list[dict]) -> str:
    stage = data.get("stage", "").strip() or "职业院校"
    topic = data.get("topic", "").strip() or "本课题"
    goal = data.get("goal", "").strip() or "能独立完成岗位典型任务"
    duration = data.get("duration", "").strip() or "2 课时"
    materials = data.get("materials", "").strip() or "常规实训设备与材料"
    misconceptions = (
        "；".join(retrieved[0]["misconceptions"]) if retrieved
        else "结合学生实际补充本课常见误区。"
    )
    basis = _fmt_basis(retrieved)
    safety_note = _fmt_safety(safety)

    return f"""【课程与课题】
{stage}专业课 · {topic}

【学段与专业】
{stage}（对接专业教学标准与岗位典型任务）

【教学目标】
1. 能说出{topic}的核心要求与应用场景；
2. 能在教师指导下按规范独立完成一项与{topic}相关的岗位任务；
3. 能对照量规自评并说明改进点（对应目标：{goal}）。

【岗位任务锚点】
本课对标"{topic}"对应的真实岗位典型工作任务，学生在课堂上完成一个可交付的成果物，实现"做中学"。

【BOPPPS 教学设计】
1. 导入 Bridge：展示一个来自真实岗位的情境/问题（如客户订单或生产任务单），提问"如果是你，会怎么做"，建立学习与岗位的关联。
2. 目标 Objectives：用 3 条可观察目标告知学生本课结束时"能做到什么"。
3. 前测 Pre-assessment：用 3 道小题/一次快速操作，摸清学生的先备知识与技能，据此决定参与式环节的 support 强度。
4. 参与式学习 Participatory（核心环节，{duration}中占时最多）：创设岗位任务情境→学生分组或独立完成任务→教师巡回指导→展示成果。任务要求：以"{topic}"为主题完成一份可交付成果，过程记录关键决策；教师提供半成品示例做示范，逐步撤除支架。
5. 后测 Post-assessment：学生提交成果并对照量规自评，教师用 2-3 道题/一次现场操作检验目标达成，与前测对比看进步。
6. 总结 Summary：师生共同提炼本课关键技能与规范，布置一个迁移到新情境的课后小任务。

【教学法依据】
采用 BOPPPS 六环节 + 任务驱动：以典型岗位任务承载知识点，参与式学习环节为核心，教师支持逐步撤除，前测后测形成闭环。

【课程思政融入点】
1. 在规范操作训练中培养严谨细致的职业习惯与工匠精神；
2. 在分组任务中培养协作沟通与责任意识（自然融入，不单独说教）。

【课标/标准依据】
{basis}

【学生常见误区（供教师预判）】
{misconceptions}

【实训安全提示】
{safety_note}

提示：当前未配置 API Key，以上为基于职教知识库与安全检查的本地演示结果；配置密钥后将由模型生成更贴合你输入的完整设计。"""


def _demo_audit(data: dict, retrieved: list[dict], safety: list[dict]) -> str:
    content = data.get("content", "").strip()
    top = retrieved[0] if retrieved else None
    basis = _fmt_basis(retrieved)

    # 演示启发式：检测"了解/掌握"等不可测量目标表述。
    if any(w in content for w in ["了解", "掌握", "熟悉", "理解"]):
        return f"""【审核结果】
需要修改。

【发现的问题】
教学目标使用了"了解/掌握/熟悉"等不可测量表述，无法判断学生是否真的达成，也不利于设计对应的考核方式。职教课堂要求目标可观察、可测量。

【问题等级】
中

【专业原因】
建构性一致要求"目标—活动—评价"对齐。写成"了解 X"，教师既无法判断教到什么程度算到位，也无法设计后测题去检验。正确写法是用"能独立完成/能说出/能操作"等行为动词。

【修改建议】
把"了解/掌握 X"改写为"能说出 X 的要点"或"能按规范独立完成 X 任务"，并补上达成标准。

【推荐表达】
将"了解 BOPPPS 教学模式"改为"能说出 BOPPPS 六个环节的名称，并能为一节课写出各环节的要点"。

【课标/标准依据】
{basis}

提示：当前未配置 API Key，以上为本地演示审核结果。"""

    if any(s["level"] == "high" for s in safety):
        joined = "；".join(s["advice"] for s in safety if s["level"] == "high")
        return f"""【审核结果】
需要修改（实训安全）。

【发现的问题】
文本/方案涉及高风险实训操作，未给出充分安全说明与替代方案。

【问题等级】
高

【专业原因】
职业院校实训必须把安全规范纳入教学设计，涉及机械、用电、化学品的操作须先培训、佩戴防护、教师现场监督，并提供低风险的替代练习路径。

【修改建议】
移除或替换高风险步骤，改用仿真/低压/环保替代材料，补充教师看护与防护说明。

【推荐表达】
{joined}

【课标/标准依据】
{basis}

提示：当前未配置 API Key，以上为本地演示审核结果。"""

    concept = top["content"] if top else "请对照专业教学标准与教学法要点确认表述准确性。"
    return f"""【审核结果】
基本合理，建议微调以增强岗位适配。

【发现的问题】
表述整体无误，但可进一步体现"做中学"与真实岗位任务的关联，让学生在完成任务的过程中建构知识。

【问题等级】
低

【专业原因】
{concept}

【修改建议】
把孤立的知识讲解嵌入一个来自岗位的任务情境，明确学生的可交付成果，并在结尾增加对照量规的自评环节。

【推荐表达】
先给出真实任务情境，再讲完成该任务所需的知识技能，最后让学生即时应用并自评。

【课标/标准依据】
{basis}

提示：当前未配置 API Key，以上为本地演示审核结果。"""


def _demo_rubric(data: dict, retrieved: list[dict], safety: list[dict]) -> str:
    stage = data.get("stage", "").strip() or "职业院校"
    topic = data.get("topic", "").strip() or "本课题"
    goal = data.get("goal", "").strip() or "能按规范完成岗位任务"
    basis = _fmt_basis(retrieved)
    misconceptions = (
        "；".join(retrieved[0]["misconceptions"]) if retrieved
        else "结合课堂观察补充本班典型误区。"
    )
    safety_note = _fmt_safety(safety)

    return f"""【资源概述】
为"{topic}"（{stage}）配套的实训任务单与技能考核量规，覆盖"任务—练习—评价"，帮教师把教-学-评串成闭环（对应目标：{goal}）。

【实训任务单】
- 任务情境：某岗位接到一项与"{topic}"相关的真实工作任务，需要在规定时间内交付成果。
- 任务要求：按岗位规范完成，过程记录关键决策，成果可展示、可评价。
- 学生产出物：一份可交付的成果 + 一份简要的操作/决策说明。
- 完成时限：与课时安排一致，建议留 1/3 时间用于展示与自评。

【技能考核量规】
| 评价维度 | 优秀 | 良好 | 合格 | 不合格 |
|---|---|---|---|---|
| 操作规范 | 全程按岗位规范，无安全隐患 | 基本规范，个别细节需提醒 | 主要步骤正确，有少量违规 | 关键步骤错误或存在风险 |
| 成果质量 | 成果完整、可直接使用 | 成果完整，有少量瑕疵 | 成果基本成型，有明显不足 | 成果无法使用 |
| 职业素养/安全 | 主动遵守安全与协作规范 | 遵守安全规范 | 需提醒才遵守 | 忽视安全或协作 |
| 决策说明 | 能清晰说出为何这样做 | 能说明主要理由 | 说明较笼统 | 无法说明依据 |

【配套练习】
1.（记忆）说出完成"{topic}"任务的关键步骤。
2.（理解）为什么某一步骤必须按规范执行？违反了会有什么后果？
3.（应用）给出一个新情境，让学生判断应如何调整做法并说明理由。
（答案要点请结合课标准备，此处为演示模板。）

【安全提示】
{safety_note}

【课标/标准依据】
{basis}

提示：当前未配置 API Key，以上为基于职教知识库的本地演示结果；配置密钥后将由模型生成更贴合你输入的量规。常见误区参考：{misconceptions}"""


def _demo_diagnose(data: dict, retrieved: list[dict], safety: list[dict]) -> str:
    stage = data.get("stage", "").strip() or "职业院校"
    topic = data.get("topic", "").strip() or "本课题"
    errors = data.get("errors", "").strip() or "（未提供，依据教学法常见误区生成）"
    basis = _fmt_basis(retrieved)
    misconceptions = (
        "；".join(retrieved[0]["misconceptions"]) if retrieved
        else "结合课堂观察补充本班典型误区。"
    )

    return f"""【诊断目标】
针对"{topic}"（{stage}），检测学生是否"真会"而非"照做会/凭印象会"。
教师提供的高频错误 / 学生原话：{errors}

【诊断题】
1. 情境判断题：给出一个略有变化的新任务情境，让学生独立判断该怎么做并说明理由。
   参考答案：能迁移原理、说出依据者为真会；只会照搬步骤、说不出理由者为假会。
   对应薄弱点：只会照做，未形成可迁移的理解。
2. 辨析题：给出两个相似做法，问哪一个符合岗位规范、为什么。
   参考答案：能指出关键区别与后果者达标。
   对应薄弱点：概念混淆、规范意识薄弱。
3. 开放操作题：让学生在无提示下完成一个小型任务并口头解释每一步。
   参考答案：观察操作是否规范、解释是否到位。
   对应薄弱点：操作依赖提示、缺乏独立完成任务的能力。

【解析与教学建议】
学生常停留在"照着做并没有错"，但换情境就无从下手。建议在实训中多采用"变式任务"（改变表面条件、不点名方法），要求学生先说明依据再动手；对"说不出理由"的学生，用半成品任务搭支架、逐步撤除。

【课标/标准依据】
{basis}

提示：当前未配置 API Key，以上为基于职教知识库的本地演示结果；配置密钥后将生成更贴合你输入的诊断题。常见误区参考：{misconceptions}"""

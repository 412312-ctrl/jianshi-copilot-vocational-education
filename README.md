# 匠师 Copilot · 职教教学设计助手

> 面向职业院校专业课教师的 AI 教学设计与评价 Agent：把 **BOPPPS、任务驱动、岗课赛证、课程思政、实训安全** 等职教方法论，固化进「教学设计 → 内容审核 → 技能考核 → 薄弱点诊断」的完整备课闭环。

- **仓库地址**：<https://github.com/412312-ctrl/jianshi-copilot-vocational-education>
- **技术关键词**：Python 标准库零依赖 · HTTP + SSE 流式输出 · LLM（DeepSeek / OpenAI 兼容接口）· Prompt Engineering · ReAct Agent 工作流 · 稀疏检索 RAG · 原生 HTML/CSS/JS
- **运行门槛**：Python 3.10+（开发机 Python 3.13 / 3.14 实测通过；Render 使用平台 Python 3 运行时，项目零第三方依赖）；**不配置任何 API Key 也能以「演示模式」离线完整运行**。
- **🌐 在线演示（Render 免费实例，已部署并通过公网验证）**：<https://jianshi-copilot.onrender.com> —— 打开即用；未配置大模型密钥时自动运行「演示模式」，教学设计 / 内容审核 / 考核量规 / 薄弱点诊断四大功能均可完整走通。免费实例闲置会休眠，首次打开可能等待约 50 秒甚至更久的冷启动（Render 官方提示可能延迟 50 秒以上）。
- **来源声明**：本项目是在开源项目 [Zhf0826/ScienceCopilot](https://github.com/Zhf0826/ScienceCopilot)（小学科学教师 AI 助手）基础上进行**二次开发**的职业教育版本，详见第八节《来源与二次开发说明》。

---

## 目录

1. [项目背景](#一项目背景)
2. [功能模块](#二功能模块)
3. [技术架构](#三技术架构)
4. [目录结构](#四目录结构)
5. [快速开始（运行方法）](#五快速开始运行方法)
6. [环境变量与配置](#六环境变量与配置)
7. [测试方式](#七测试方式)
8. [来源与二次开发说明（重要）](#八来源与二次开发说明重要)
9. [部署到 Render](#九部署到-render)
10. [安全与隐私说明](#十安全与隐私说明)
11. [面试作品集导览与界面预览](#十一面试作品集导览与界面预览)

---

## 一、项目背景

职业院校专业课教师（尤其是青年教师、企业转岗教师）备课时有四个真实痛点，通用 AI 聊天工具并没有真正解决：

1. **目标不可测量**：教案常写「了解 / 掌握 X」，教完无法判断学生是否达成，教学与考核对不上；
2. **脱离岗位任务**：教学设计是孤立知识点，学生学完不知道能干什么，违背「做中学」与理实一体化；
3. **考核主观**：技能操作缺乏可打分的量规，凭印象给分、标准不一；
4. **实训安全风险**：涉及设备、用电、化学品时缺乏系统评估、处置建议与低风险替代方案。

匠师 Copilot 的定位不是「又一个会聊天的 AI」，而是一个**懂职教、有依据、可追溯**的教学协作者：在生成与审核环节自动完成专业判断，并把每一步的依据（检索到的知识库条目、Agent 推理轨迹、安全检查结果）展示给教师。

---

## 二、功能模块

### 2.1 四大核心功能（对应四个 SSE 接口）

| 功能 | 接口 | 教师输入 | 输出内容 |
|---|---|---|---|
| 📐 BOPPPS 教学设计 | `POST /api/design` | 学段专业、课题、教学目标、课时、实训材料 | BOPPPS 六环节教案，参与式学习内嵌真实岗位任务，附教学法依据、课程思政融入点、常见误区与安全提示 |
| ✅ 教学内容审核 | `POST /api/audit` | 粘贴教案 / 讲稿 / 任务单文本 | 审核结论、问题等级（高/中/低）、专业原因、修改建议、推荐表达、课标依据与实训安全结论 |
| 📊 技能考核量规 | `POST /api/rubric` | 学段专业、课题、目标、方案要点 | 实训任务单 + 四级评分量规（含职业素养 / 安全维度）+ 分层配套练习 |
| 🔎 技能薄弱点诊断 | `POST /api/diagnose` | 课题、班级高频错误 / 学生原话 | 情境判断题、辨析题、开放操作题，标注对应薄弱点，附解析与教学建议 |

辅助接口与页面：

- `GET /api/status`：返回当前是否为演示模式、模型名与接口地址；
- `GET /`（首页 `index.html`）、`/app.html`（工作台）、`/intro.html`（项目介绍页）；
- 所有生成接口使用 `text/event-stream`（SSE）流式返回，处理期间发送心跳注释，避免云平台请求超时；最终 `done` 事件统一包含 `trace`（推理轨迹）、`retrieved`（检索依据）、`safety`（安全结果）、`result`（成稿）、`demo`（是否演示模式）。

### 2.2 透明可信的产品设计

每项结果同时展示三样东西，避免黑盒生成：

- **Agent 推理轨迹**：思考 → 调用工具 → 观察 → 作答，逐步可见；
- **知识库来源卡片**：命中的主题、适用学段、标准依据（`standard_ref`）与命中关键词；
- **实训安全预案**：风险等级、处置建议与低风险替代方案。

前端还提供「改一改」定向迭代（把上一版结果与修改意见注入提示词）、一键复制、导出 Markdown、浏览器打印、本机历史记录（localStorage）与反馈入口。

---

## 三、技术架构

### 3.1 四层 AI 能力

```text
┌──────────────────────────────────────────────┐
│ 前端：原生 HTML/CSS/JS（无框架、无构建）         │
│ 首页 / 工作台 / 介绍页 · SSE 流式渲染            │
│ 推理轨迹 + 依据卡片 + 安全预案 + 改一改/导出/历史 │
└───────────────────┬──────────────────────────┘
                     │ SSE（text/event-stream）
┌───────────────────▼──────────────────────────┐
│ app.py：Python 标准库 http.server 服务          │
│ 静态路由 + 4 个生成接口 + /api/status + 心跳     │
└───────────────────┬──────────────────────────┘
                     │
┌───────────────────▼──────────────────────────┐
│ agent.py：ReAct 风格 Agent 编排                 │
│  · 有 Key：真实 function calling 工具循环       │
│  · 无 Key：确定性演示分支（工具仍真实调用）       │
└──────────┬───────────────────────┬───────────┘
           │                       │
   ┌───────▼────────┐      ┌───────▼────────┐
   │ tools.py       │      │ prompts.py     │
   │ 两个工具+schema │      │ 角色/约束/格式  │
   └───────┬────────┘      └────────────────┘
           │
   ┌───────▼────────────────────────────────┐
   │ rag.py + kb/：职教知识库（稀疏检索 RAG）  │
   │ curriculum.json / safety.json           │
   └────────────────────────────────────────┘
           │
   ┌───────▼────────┐
   │ llm.py：LLM 客户端（OpenAI 兼容协议）      │
   └────────────────┘
```

1. **LLM 层**：通过 OpenAI 兼容的 `/chat/completions` 接口调用模型，默认 DeepSeek（可切换 OpenAI 或任意兼容端点）；
2. **Prompt 层**：4 套系统提示词，统一采用「角色设定 + 约束条件 + 固定【栏目】输出格式」，内嵌职教方法论；
3. **Agent 层**：ReAct 风格「规划 → 调用工具 → 观察 → 作答」循环，最多 `AGENT_MAX_ITERATIONS` 轮，支持 function calling；
4. **RAG 层**：基于关键词匹配 + 学段加权的**稀疏检索**（非向量检索），离线可用、命中原因透明可追溯；安全规则匹配支持否定语境识别（如「避免明火」不会被误报为存在明火风险）。

### 3.2 双分支降级设计（面试演示稳定）

- **配置了 API Key**：走真实模型 + function calling；
- **未配置 API Key**：自动进入演示模式（`demo=true`）。此时 `retrieve_teaching_kb`（知识库检索）与 `check_training_safety`（安全检查）仍是**真实执行的工具调用**，只有最终成稿由确定性模板合成，因此离线也能完整展示 Agent + RAG 流程，且不会把模板结果冒充为模型生成。

### 3.3 后端模块职责

| 文件 | 职责 |
|---|---|
| `app.py` | HTTP 服务、静态资源路由、4 个 SSE 接口、心跳保活与统一错误出口 |
| `agent.py` | Agent 编排：真实工具调用循环与离线演示双分支、四类任务的演示成稿 |
| `llm.py` | OpenAI 兼容 Chat Completions 客户端，解析 `tool_calls`，DeepSeek 默认关闭 thinking |
| `tools.py` | 工具注册表、`retrieve_teaching_kb` 与 `check_training_safety` 实现及 function schema |
| `rag.py` | 知识库加载、稀疏检索打分、学段加权、安全规则匹配与否定语境处理 |
| `prompts.py` | 四类任务的系统提示词、用户提示构造与「改一改」上下文注入 |
| `config.py` | 全部环境变量与默认值 |
| `kb/curriculum.json` | 职教课标 / 教学法知识库条目（BOPPPS、任务驱动、课程思政、岗课赛证等） |
| `kb/safety.json` | 机械、用电、化学品、考核公平性等实训安全规则与替代方案 |
| `public/` | 首页、工作台、介绍页与全部前端脚本样式 |
| `tests/` | 25 个单元测试与 HTTP/SSE 冒烟测试 |

---

## 四、目录结构

```text
jianshi-copilot-vocational-education/
├── README.md                       # 本文件（仓库首页中文说明）
├── .gitignore                      # 根级密钥 / Python 缓存 / 系统文件忽略规则
├── render.yaml                     # ★ Render Blueprint（仓库根，一键部署实际读取的清单）
├── render_start.py                 # ★ ASCII 启动器：自动定位中文子目录「项目源码」并启动 app.py
├── 从这里开始_请看我.docx            # 整个文件夹的使用说明（Word / WPS 可打开）
├── 面试作品集/                      # ★ 求职面试直接使用的材料
│   ├── 01_先看我_面试导航.docx       # 作品集地图 + 讲述节奏 + 演示步骤
│   ├── 02_现场展示PPT.pptx          # 10 页现场展示 PPT
│   ├── 03_项目设计说明书.docx        # 背景 / 痛点 / 架构 / 方法论 / 验证
│   ├── 04_面试讲解要点.docx          # 30 秒讲稿、STAR、亮点与高频问答
│   ├── 05_演示截图/                 # 首页预览、工作台生成结果两张实拍图
│   └── _源文档/                     # 上述文档的 HTML / slide 生成源文件（可改稿）
│       ├── 从这里开始_源文件.html
│       ├── 面试作品集导航_源文件.html
│       ├── 项目设计说明书_源文件.html
│       ├── 面试讲解要点_源文件.html
│       └── PPT生成源文件/_生成源文件/  # slides、DESIGN.md、.slidep、.cache 等
└── 项目源码/                        # 可运行的产品本体（详见该目录内 README.md）
    ├── app.py  agent.py  llm.py  tools.py  rag.py  prompts.py  config.py
    ├── kb/        （curriculum.json、safety.json）
    ├── public/    （index.html、app.html、intro.html、app.js、landing.js、styles.css）
    ├── tests/     （test_agent.py、test_rag.py、test_tools.py、test_server_smoke.py）
    ├── .env.example
    ├── .gitignore
    ├── requirements.txt            # 零第三方依赖（文件内为说明注释）
    ├── runtime.txt                 # python-3.12（供云平台识别）
    ├── render.yaml                 # 子目录参考配置（一键 Blueprint 以仓库根 render.yaml 为准）
    ├── DEPLOY.md                   # 本地 / 真实模型 / Render 部署说明
    └── README.md                   # 源码层面的详细说明（原始版本，完整保留）
```

> 说明：`面试作品集/_源文档/PPT生成源文件/_生成源文件/assets/` 在原压缩包中是空目录，Git 不跟踪空目录，已在其中放置 `.gitkeep` 占位文件以保留原有文件夹层级；其余文件与原 ZIP 完全一致，未删除任何内容。

---

## 五、快速开始（运行方法）

### 5.1 环境要求

- Python **3.10 或更高版本**（代码使用了新版类型标注语法；开发机 Python 3.13.16 实测通过）；
- 无需 `pip install` 任何第三方包：服务端仅使用 Python 标准库。

### 5.2 启动（演示模式，零配置）

```powershell
# 1. 克隆并进入源码目录（注意是「项目源码」子目录）
git clone https://github.com/412312-ctrl/jianshi-copilot-vocational-education.git
cd jianshi-copilot-vocational-education/项目源码

# 2. 直接启动
python app.py
```

看到类似输出后，用浏览器打开 <http://localhost:8000>：

```text
职教教学设计助手 · 匠师 Copilot 已启动 -> http://0.0.0.0:8000  [演示模式(无 API Key)]
```

- 首页：`http://localhost:8000/`
- 工作台：`http://localhost:8000/app.html`
- 项目介绍：`http://localhost:8000/intro.html`
- 状态接口：`http://localhost:8000/api/status`

### 5.3 更换端口 / 仅本机监听

```powershell
# Windows PowerShell
$env:PORT="8080"; $env:HOST="127.0.0.1"; python app.py
```

```bash
# macOS / Linux
PORT=8080 HOST=127.0.0.1 python app.py
```

---

## 六、环境变量与配置

所有配置均从环境变量读取（见 `项目源码/config.py`）。**不设置任何密钥时自动进入演示模式。**

| 变量名 | 作用 | 默认值 / 示例 |
|---|---|---|
| `HOST` | 监听地址；本地调试建议 `127.0.0.1`，云平台 / 容器用 `0.0.0.0` | `0.0.0.0` |
| `PORT` | 监听端口；云平台通常自动注入 | `8000` |
| `DEEPSEEK_API_KEY` | DeepSeek 密钥，**优先使用**；为空则检查 OpenAI | 空（演示模式） |
| `OPENAI_API_KEY` | OpenAI 或任意 OpenAI 兼容服务的密钥（未设 DeepSeek 时回退） | 空 |
| `OPENAI_BASE_URL` | 自定义兼容接口地址 | DeepSeek：`https://api.deepseek.com`；否则 `https://api.openai.com/v1` |
| `OPENAI_MODEL` | 模型名称 | DeepSeek：`deepseek-chat`；否则 `gpt-4.1-mini` |
| `AGENT_MAX_ITERATIONS` | Agent 单任务最大工具循环轮数，防止无限调用 | `6` |
| `RAG_TOP_K` | RAG 每次返回的知识库片段数 | `4` |

PowerShell 接入真实模型示例：

```powershell
$env:DEEPSEEK_API_KEY="sk-你的密钥"
python app.py
```

macOS / Linux 示例：

```bash
export DEEPSEEK_API_KEY="sk-你的密钥"
python app.py
```

也可使用 OpenAI 兼容端点：

```powershell
$env:OPENAI_API_KEY="你的密钥"
$env:OPENAI_BASE_URL="https://your-openai-compatible-endpoint/v1"
$env:OPENAI_MODEL="your-model-name"
python app.py
```

> **关于 `.env` 文件的重要说明**：仓库提供了 `项目源码/.env.example` 作为变量清单模板，但本项目**没有集成 `python-dotenv`，程序不会自动加载 `.env` 文件**。本地运行请按上面的方式在终端设置环境变量，或在 Render / Docker 等平台的环境变量配置页填写；如果你希望使用 `.env` 文件，可自行安装 `python-dotenv` 并在 `config.py` 顶部调用 `load_dotenv()`。真实 `.env` 已被 `.gitignore` 忽略，**切勿把密钥提交到仓库**。

---

## 七、测试方式

在 `项目源码` 目录下执行：

```powershell
python -m unittest discover -s tests
```

预期结果（2026-12-18 在 Python 3.13.16 / Windows 实测）：

```text
.........................
----------------------------------------------------------------------
Ran 25 tests in 1.0s 左右

OK
```

| 测试文件 | 用例数 | 覆盖内容 |
|---|---:|---|
| `tests/test_agent.py` | 6 | 四类任务的演示分支成稿、未知任务异常、真实工具调用的消息往返与 `tool_call_id` 传递 |
| `tests/test_rag.py` | 7 | BOPPPS 检索命中、返回结构、学段加权、安全规则命中 / 否定语境 / 替代方案 / 无风险场景 |
| `tests/test_tools.py` | 4 | 两个工具执行结果、schema 注册完整性、未知工具兜底 |
| `tests/test_server_smoke.py` | 8 | 启动真实 HTTP 服务，验证 `/api/status`、四个 SSE 接口的 `done` 负载、安全替代方案与三个页面可访问 |
| **合计** | **25** | 全部通过 |

---

## 八、来源与二次开发说明（重要）

### 8.1 上游来源

本项目是在 GitHub 公开项目 **[Zhf0826/ScienceCopilot](https://github.com/Zhf0826/ScienceCopilot)**（原定位：面向小学 3–6 年级科学教师的 AI 助手，采用 LLM + Prompt + Agent + RAG 架构）的基础上，面向**职业教育**场景进行二次开发的版本。在此向上游作者的开源工作致谢。

### 8.2 哪些沿用了上游，哪些做了职教重构

为避免把二次开发成果误述为全部原创，现将 2026-12-18 对上游 `main` 分支的逐文件核查结果如实列出：

- **沿用的部分**：整体工程目录与技术骨架、「LLM + Prompt + Agent + RAG」四层架构、ReAct 工具调用循环、SSE 流式服务、无 Key 演示双分支、稀疏检索与工具注册机制、透明展示推理轨迹 / 检索来源 / 安全提示的产品理念，以及少量未改动的工程文件。
- **逐文件哈希比对结果**：`项目源码/` 共 26 个文件，其中 `.gitignore`、`llm.py`、`runtime.txt` **3 个文件与上游完全一致**；其余 **23 个文件均存在不同程度的修改**。
- **面向职教的重构与新增**：
  1. 产品定位与品牌：由「小学科学教师助手」改为「职教教学设计助手 · 匠师 Copilot」；
  2. 四大功能替换为 BOPPPS 教学设计、教学内容审核、技能考核量规、技能薄弱点诊断；
  3. 知识库由小学科学课标 / 实验安全替换为职教教学法（BOPPPS、任务驱动、岗课赛证、课程思政）与实训安全规则库；
  4. 全部提示词按职教方法论重写，输出固定的职教栏目结构；
  5. 前端页面、文案、交互默认值与视觉样式重做；
  6. 测试用例按新功能重写 / 扩充（25 项）；
  7. 新增根目录与 `面试作品集/` 下的导航、PPT、设计说明书、讲解要点、演示截图及可改稿源文件。

这是一次「取架构骨架、换专业内核」的二次开发：既保留了上游经过验证的 Agent 工程结构与产品理念，也在职教领域内容、功能与材料上做了实质性重构与扩充。

### 8.3 许可证状态（请务必注意）

- 截至 **2026-12-18** 核查，上游仓库 `Zhf0826/ScienceCopilot` **未包含 `LICENSE` 文件，其 README 中也没有许可证声明**，GitHub 未识别到任何开源许可证。因此，**上游代码的使用、修改与再分发条款应以原作者及上游仓库的最新声明为准**；本仓库不替上游代码授予任何许可证。
- 本仓库公开目的为**学习、教学研究与求职作品集展示**，并已按要求明确标注上游来源、不虚构原创成果。若上游作者或相关权利人认为本仓库内容存在授权问题，可通过仓库 Issue 联系，我会及时补充授权说明、转为私有或删除相关内容。
- 本仓库中职教领域的新增 / 改写内容，欢迎在保留本来源声明的前提下交流参考；在正式添加开源许可证之前，默认仍保留作者的相应权利。

---

## 九、部署到 Render

### 9.1 已上线的演示地址

- **线上地址**：<https://jianshi-copilot.onrender.com>（Render 免费 Web Service，服务名 `jianshi-copilot`，Python 3 运行时，Oregon 区域，由仓库根 Blueprint 创建并托管；启动命令 `python render_start.py`，健康检查路径 `/`）。
- **首次上线**：Blueprint 基于提交 `590f091` 一次性部署成功（构建 + 启动约 38 秒），控制台状态 Live；之后 `main` 分支更新可重新部署，线上实际运行的提交以 Render 控制台 Deploys 页的 Live 记录为准（纯文档提交不影响运行时代码）。
- **公网验收结果**：`/`、`/app.html`、`/styles.css`、`/app.js` 均返回 200；`GET /api/status` 返回 `"demo": true`；经公网对 `/api/design` 发起 POST，返回 `text/event-stream`，完整收到 `type=done` 结束事件，BOPPPS 成稿、RAG 课标/安全依据与安全检查均正常；并经多个境外外部节点（巴西、加拿大、德国、俄罗斯、美国）HTTP 200 验证匿名可访问。

### 9.2 为什么仓库根还有一个 render.yaml 和 render_start.py

应用本体位于中文目录 `项目源码/` 内，而 Render Blueprint 的 `services[].rootDir` 字段只允许匹配正则 `^[A-Za-z0-9-_./ ]*$`，直接填写 `rootDir: 项目源码` 会被平台校验拒绝（报错 `RootDir must match re ...`）。为**不移动、不重命名原始中文目录**，在仓库根新增了两个文件：

- 根 `render.yaml`：Render Blueprint 实际读取的部署清单。**不设置 `rootDir`**，构建命令为零依赖的 `echo`，启动命令为 `python render_start.py`，健康检查路径为 `/`，只显式设置 `HOST=0.0.0.0`；**`PORT` 由 Render 运行时自动注入，切勿在 yaml 中硬编码**。
- 根 `render_start.py`：纯 ASCII 启动器。运行时自动扫描仓库根下含 `app.py` 的直接子目录（即 `项目源码/`），将其加入 `sys.path`、切换工作目录后以 `__main__` 方式执行 `app.py`，从而绕开平台对非 ASCII `rootDir` 的限制。
- `项目源码/render.yaml`：随原始项目保留的**子目录参考配置**（其中 `PORT=8000` 等写法适用于手动把 Root Directory 设为该子目录的场景）；通过根 Blueprint 一键部署时，以上层根 `render.yaml` 与 `render_start.py` 为准。

### 9.3 自己重新部署

**方式 A：Blueprint 一键部署（推荐，与本次上线一致）**

1. 将本仓库推送到你自己的 GitHub 账号；
2. 打开 Render 控制台 **New → Blueprint**，选择该仓库（或直接访问 `https://dashboard.render.com/blueprint/new?repo=<你的仓库完整 Git 地址>`）；
3. Blueprint Name 可填 `jianshi-copilot-blueprint`，Branch 选 `main`，Blueprint Path 留空（即读取仓库根 `render.yaml`），点击 **Deploy Blueprint**；
4. 约 1 分钟后服务状态变为 **Live**，通过 `https://<服务名>.onrender.com` 访问。

**方式 B：手动 New Web Service（不使用 Blueprint）**

1. Render → **New → Web Service** → 选择本仓库；
2. **Root Directory 留空**（不要填中文目录名）；Build Command 填 `echo skip`；Start Command 填 `python render_start.py`；Health Check Path 填 `/`；Instance Type 选 **Free**；
3. 环境变量添加 `HOST=0.0.0.0`；**不要手动设置 `PORT`**（Render 自动注入）；
4. 点击 **Create Web Service**，等待构建与健康检查通过。

> **关于自动部署与手动发布**：Blueprint 创建的服务，其 Auto-Deploy 由根 `render.yaml` 的 `autoDeploy` 字段统一管理，控制台开关可能显示为禁用；若向 `main` 推送后 Deploys 页没有自动出现新部署（例如仓库以 Public Git URL 而非 GitHub App 方式接入时可能没有推送 Webhook），在服务页右上角点击 **Manual Deploy → Deploy latest commit** 即可手动拉取最新 `main` 发布。部署期间旧版本继续提供服务，新版本健康检查通过后自动切换。Settings → Deploy 页还提供该服务专属的 Deploy Hook（属于机密地址，**切勿提交到公开仓库或写进 README**）。

### 9.4 接入真实大模型（可选）

在 Render 服务的 **Environment** 中添加 Secret 类型变量 `DEEPSEEK_API_KEY`（或改用 OpenAI 兼容接口时同时配置 `OPENAI_API_KEY`、`OPENAI_BASE_URL`、`OPENAI_MODEL`），保存后 Render 会自动重新部署。不配置密钥时，系统始终运行可完整操作的本地演示模式，接口返回中以 `"demo": true` 明确标识，不冒充真实模型结果。

> 更详细的本地 / 云端说明另见 [`项目源码/DEPLOY.md`](项目源码/DEPLOY.md)。Render 免费实例长时间无访问会休眠，首次打开可能等待约 30–60 秒；免费额度与休眠策略以 Render 官方最新说明为准。

---

## 十、安全与隐私说明

- 仓库中**不包含任何真实 API Key、密码或 Token**：密钥只通过环境变量注入；`.env.example` 中的密钥字段为空，文档里的 `sk-你的密钥` 仅为占位示例。
- 根目录与 `项目源码/` 下的 `.gitignore` 均会忽略真实 `.env`、Python 缓存与虚拟环境目录。
- 前端历史记录与反馈仅保存在访问者本机浏览器 `localStorage`，不会上传到第三方；模型请求由后端服务端直发所配置的 LLM 接口，密钥不会暴露给浏览器。
- 知识库 `kb/*.json` 为教学法与安全规则的**示例整理**，用于产品演示；正式教学、教研或安全规程引用时，请核对对应专业教学标准与官方安全规范原文。
- 演示模式的最终成稿由本地模板合成，接口返回中以 `"demo": true` 明确标识，不冒充真实大模型生成结果。

---

## 十一、面试作品集导览与界面预览

`面试作品集/` 已按面试使用顺序编号，WPS / Microsoft Office 均可直接打开：

1. **`01_先看我_面试导航.docx`**：作品集地图、3 分钟讲述节奏、现场演示步骤与自检清单；
2. **`02_现场展示PPT.pptx`**：10 页现场展示 PPT；
3. **`03_项目设计说明书.docx`**：项目背景、痛点、产品方案、技术架构、二次开发对照与验证情况；
4. **`04_面试讲解要点.docx`**：30 秒自我介绍、STAR 叙事、三大亮点与高频问答；
5. **`05_演示截图/`**：无法现场启动服务时可直接使用的实拍截图；
6. **`_源文档/`**：上述文档的 HTML / slide 生成源文件，便于后续修改重新导出。

### 界面预览

首页预览：

![匠师 Copilot 首页预览](面试作品集/05_演示截图/首页预览.png)

工作台生成 BOPPPS 教学设计（左侧参数表单，右侧依据卡片、推理轨迹与成稿）：

![工作台生成结果预览](面试作品集/05_演示截图/工作台生成结果.png)

---

*本 README 最后整理于 2026-12-18。项目源码内另保留一份面向开发者的详细说明：[`项目源码/README.md`](项目源码/README.md)。*

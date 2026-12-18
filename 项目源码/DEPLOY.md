# 部署说明 · 匠师 Copilot

本项目零第三方依赖，Python 标准库即可运行。提供三种使用方式。

## 方式一：本地演示（推荐，零配置）

```bash
cd 职教教学设计助手
python app.py
# 打开 http://localhost:8000
```

- 无需 API Key，自动进入**演示模式**。
- 演示模式下 `retrieve_teaching_kb` / `check_training_safety` 仍是真实工具调用，只有最终答案用模板合成——能完整展示 Agent + RAG 流程，适合面试现场稳定演示。
- 需 Python 3.10+（用到 `list[dict]` 等类型标注）。

## 方式二：接入真实模型

```bash
# Windows PowerShell
$env:DEEPSEEK_API_KEY="sk-你的密钥"
python app.py

# macOS / Linux
export DEEPSEEK_API_KEY="sk-你的密钥"
python app.py
```

接入后由模型基于工具返回的证据生成更贴合输入的方案。支持任何 OpenAI 兼容接口，通过 `OPENAI_BASE_URL` 和 `OPENAI_MODEL` 自定义。

## 方式三：部署到 Render（免费公网演示）

项目自带 `render.yaml`：

1. 把代码推送到 GitHub 仓库；
2. 在 Render 新建 Web Service，关联该仓库，它会自动读取 `render.yaml`；
3. 如需真实模型，在 Render 环境变量里添加 `DEEPSEEK_API_KEY`（标记为 Secret）；
4. 生成的公网地址可直接分享给面试官。

`render.yaml` 已配置：零依赖构建、`python app.py` 启动、`/` 健康检查、PORT/HOST 注入。

## 端口占用处理

```bash
# 换端口
PORT=8080 python app.py          # macOS/Linux
$env:PORT="8080"; python app.py  # Windows PowerShell
```

## 验证

```bash
python -m unittest discover -s tests   # 25 项测试
```

## 常见问题

- **中文乱码**：前端统一 UTF-8，无需额外处理；终端输出异常时设置 `PYTHONIOENCODING=utf-8`。
- **Python 版本**：需 3.10+；低于此版本会因类型标注语法报错。
- **页面打不开**：确认 HOST/PORT 与浏览器地址一致；本地演示用 `127.0.0.1`，容器内用 `0.0.0.0`。

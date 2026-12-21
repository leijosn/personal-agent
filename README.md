# Personal Agent

一个**零依赖框架、OpenAI 兼容协议**的私人 Agent 模板：模型自己决定调哪个工具、调几次，代码负责执行和回填。
不是又一个聊天壳子——重点是「工具编排 + 会话记忆 + 可免费部署 + 定时任务」这套最小闭环。

```
POST /chat ──▶ Agent 循环 ──▶ 模型(OpenAI 兼容) ──▶ tool_calls ──▶ tools.py
                    ▲                                              │
                    └──────────── role=tool 回填结果 ◀──────────────┘
```

## 3 步跑起来（本机 / 免费模型都行）

```bash
git clone https://github.com/leijosn/personal-agent.git
cd personal-agent
python -m venv .venv && source .venv/bin/activate    # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env      # 填一个 key，下面三种任选
uvicorn app.main:app --reload --port 8000
```

```bash
curl -s http://127.0.0.1:8000/chat -H "Content-Type: application/json" \
  -d '{"message":"现在几点？顺便算下 26/83 是多少百分比，保留一位小数","session_id":"demo"}'
```

返回里同时给出 `answer` 和 `steps`（每次工具调用的入参和返回值都在里面，方便排查模型瞎调）。

## 选模型：改一行环境变量，不改代码

| provider | 免费情况 | 需要的环境变量 |
|---|---|---|
| `ollama` | 本机跑，零边际成本 | `OLLAMA_BASE_URL` / `OLLAMA_MODEL` |
| `gemini` | 免费层够个人练手（注意免费层会用于产品改进） | `GEMINI_API_KEY` |
| `groq` | 免费层 30 次/分、1000 次/天，延迟低 | `GROQ_API_KEY` |
| `openrouter` | 免费模型 20 次/分、50 次/天 | `OPENROUTER_API_KEY` |
| `openai` | 任意兼容端点（含国内中转） | `OPENAI_API_KEY` + `OPENAI_BASE_URL` |

> GitHub Models 已于 2026-07-30 下线，别照老教程用 GitHub token 调模型。

## 免费部署

**Render（推荐，Python 直接跑）**：仓库里已带 `render.yaml`，New → Blueprint → 选这个仓库 → 填 `GEMINI_API_KEY` 即可。
免费实例闲置 15 分钟休眠，冷启动约 1 分钟，个人演示够用。

**Cloudflare Workers**：只适合薄壳（10ms CPU/请求），重 Python 依赖不建议。

**GitHub Actions（定时任务）**：`.github/workflows/daily-report.yml` 每天 08:00（北京时间）跑一次
`python -m scripts.cron_report`，把结果写进 `reports/YYYY-MM-DD.md` 并自动提交。
需要在仓库 Settings → Secrets 里加 `GROQ_API_KEY`（或 `GEMINI_API_KEY`），Variables 里设 `AGENT_PROVIDER`。

## 目录

```
app/
  config.py     # provider / model / 步数上限，全部来自环境变量
  tools.py      # calc（ast 白名单求值）、now、search_notes + JSON Schema
  agent.py      # function calling 循环，MAX_STEPS 防死循环
  memory.py     # SQLite 存最近 N 轮
  main.py       # /chat /health /memory
scripts/cron_report.py   # 定时任务入口
tests/test_tools.py      # 工具层单测，不烧 token
docs/ARCHITECTURE.md     # 分层理由 + 已知边界
```

## 私人知识库

`search_notes` 默认读公开的示例笔记 `data/notes.md`；想放自己的资料就把 `.env` 里的
`NOTES_PATH` 指向 `data/notes.local.md`（该后缀已在 `.gitignore` 里，纯本地、不会推到远端）。

## 接口

| 方法 | 路径 | 说明 |
|---|---|---|
| GET | `/health` | 当前 provider / model，配置错会直接报出来 |
| POST | `/chat` | `{message, session_id, with_history}` → `{answer, tool_calls, steps}` |
| GET | `/memory/{session_id}` | 查看该会话最近消息 |
| DELETE | `/memory/{session_id}` | 清空该会话 |

## 已知边界

- 记忆只留最近 N 条，不做摘要压缩。
- 工具串行执行，没有并行。
- **没有鉴权**，公网部署请自己加 token 或放内网。
- 一次 `/chat` 可能触发 2~4 次模型调用，注意免费额度。

## 测试

```bash
pytest -q          # 只测工具层，不需要 key
```

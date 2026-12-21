# 架构

```
客户端(curl / 网页 / 定时任务)
        │  POST /chat {message, session_id}
        ▼
   FastAPI (app/main.py)
        │  ① 取最近 N 条历史 (app/memory.py → SQLite)
        ▼
   Agent 循环 (app/agent.py)
        │  ② 调模型：带上 tools 的 JSON Schema
        │  ③ 模型返回 tool_calls → 执行 app/tools.py 里的纯函数
        │  ④ 把结果以 role=tool 回填，再问一次
        ▼
   模型提供方（OpenAI 兼容协议：Ollama / Gemini / Groq / OpenRouter）
```

## 为什么这样切

| 层 | 职责 | 为什么单独拆 |
|---|---|---|
| `config.py` | 把"用哪家模型"收敛成环境变量 | 换模型不改代码，免费额度用完能立刻切 |
| `tools.py` | 工具实现 + JSON Schema + 统一入口 | 纯函数可直接单测，不用烧 token |
| `agent.py` | 只负责"调模型 → 执行工具 → 回填"循环 | 换循环策略（加反思、加并行）只动这一处 |
| `memory.py` | SQLite 存最近 N 轮 | 无外部依赖，重启不丢；要升级再换 Postgres |
| `main.py` | HTTP 层 | 部署形态（Render / 容器 / 本机）随便换 |

## 已知边界

- 记忆只保留最近 N 条，不做摘要压缩，长对话会丢早期信息。
- 工具串行执行，没有并行；工具总数少时够用。
- 没有鉴权，公网部署请先加一层 token 或放到内网。
- 免费额度：`/chat` 每次请求可能触发 2~4 次模型调用，注意配额。

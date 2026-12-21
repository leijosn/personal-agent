# 本地笔记示例（search_notes 工具检索的就是这份文件）

- 项目一：本地 RAG 求职知识库，26 份资料切成 83 个切片，768 维向量，检索用 0.75 向量 + 0.25 关键词混合打分。
- 项目一评测：自建文档级召回评测，top6 覆盖 34.0% → 78.7%，top20 达 83.0%。
- 项目二：JD 匹配 Agent，模型通过 Function Calling 自己决定调用顺序，MAX_STEPS=8 防死循环，单轮最多读 4 份 JD。
- 工程口子：Flask 提供 11 个 RESTful 接口，SQLAlchemy 管数据，接口压测用 JMeter / Locust。
- 部署习惯：优先 Ollama 本地模型（qwen3:4b + num_ctx=8192），API 提供方支持 OpenAI 兼容协议，换模型只改环境变量。
- 换知识库：把 NOTES_PATH 指向自己的笔记文件（例如 data/notes.local.md）即可，示例文件留着当模板。

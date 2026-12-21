"""定时任务入口：每天让 agent 汇报一次（可改成任意巡检/日报逻辑）。

GitHub Actions 里通过 `python -m scripts.cron_report` 调用，
结果写进 reports/YYYY-MM-DD.md，再由 workflow 提交回仓库。
"""
from __future__ import annotations

import os
from datetime import datetime
from pathlib import Path

from app.agent import run_agent

PROMPT = os.getenv(
    "CRON_PROMPT",
    "请做一次简短的自检日报：1) 用 now 工具报当前时间；2) 用 calc 算一下 26/83 的百分比，"
    "保留一位小数；3) 用 search_notes 查关键词 RAG，把命中的行引用出来。"
    "最后用 3 行以内总结，不要客套。",
)


def main() -> None:
    result = run_agent(PROMPT)
    today = datetime.now().strftime("%Y-%m-%d")
    out_dir = Path("reports")
    out_dir.mkdir(exist_ok=True)
    out_file = out_dir / f"{today}.md"

    lines = [
        f"# Agent 日报 {today}",
        "",
        f"- 工具调用次数：{result.tool_calls}",
        "",
        "## 回答",
        "",
        result.answer,
        "",
        "## 轨迹",
        "",
    ]
    for step in result.steps:
        if step.kind == "tool_call":
            lines.append(f"- 调用 `{step.detail['name']}` 参数 `{step.detail['arguments']}`")
        elif step.kind == "tool_result":
            preview = str(step.detail["output"]).replace("\n", " ")[:160]
            lines.append(f"- 返回 `{preview}`")

    out_file.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"written: {out_file}")


if __name__ == "__main__":
    main()

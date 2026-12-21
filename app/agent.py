"""最小可用的 function calling 循环：模型决定调哪个工具、调几次，代码负责执行。"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from typing import Any

from openai import OpenAI

from .config import Settings, get_settings
from .tools import TOOLS, call_tool

SYSTEM_PROMPT = """你是一个本地运行的私人助理 Agent。
规则：
1. 能算数、问时间、查本地笔记时，优先调用工具，不要凭记忆作答。
2. 调用工具前先用一句话说明你要做什么，再调用。
3. 工具返回错误时，换一种方式再试一次，不要重复同样的调用。
4. 最终回答用中文，结论先行；不确定的信息要明确说"不确定"，不要编造。
"""


@dataclass
class Step:
    kind: str  # tool_call | tool_result | answer
    detail: dict[str, Any]


@dataclass
class AgentResult:
    answer: str
    steps: list[Step] = field(default_factory=list)
    tool_calls: int = 0


def build_client(settings: Settings) -> OpenAI:
    return OpenAI(
        api_key=settings.api_key,
        base_url=settings.base_url,
        timeout=settings.timeout,
        max_retries=2,
    )


def run_agent(
    user_message: str,
    history: list[dict[str, str]] | None = None,
    settings: Settings | None = None,
) -> AgentResult:
    """执行一次完整的「用户提问 → 多轮工具调用 → 最终回答」。

    history 只放历史对话（role/content 文本），不放工具消息，
    避免不同提供方对 tool 消息格式要求不一致。
    """
    settings = settings or get_settings()
    client = build_client(settings)

    messages: list[dict[str, Any]] = [{"role": "system", "content": SYSTEM_PROMPT}]
    for item in history or []:
        if item.get("role") in {"user", "assistant"} and item.get("content"):
            messages.append({"role": item["role"], "content": item["content"]})
    messages.append({"role": "user", "content": user_message})

    result = AgentResult(answer="")

    for _ in range(settings.max_steps):
        resp = client.chat.completions.create(
            model=settings.model,
            messages=messages,
            tools=TOOLS,
            temperature=0.2,
        )
        msg = resp.choices[0].message

        if not msg.tool_calls:
            result.answer = (msg.content or "").strip()
            result.steps.append(Step("answer", {"content": result.answer}))
            return result

        messages.append(
            {
                "role": "assistant",
                "content": msg.content or "",
                "tool_calls": [
                    {
                        "id": tc.id,
                        "type": "function",
                        "function": {
                            "name": tc.function.name,
                            "arguments": tc.function.arguments or "{}",
                        },
                    }
                    for tc in msg.tool_calls
                ],
            }
        )

        for tc in msg.tool_calls:
            try:
                args = json.loads(tc.function.arguments or "{}")
            except json.JSONDecodeError:
                args = {}
            output = call_tool(tc.function.name, args)
            result.tool_calls += 1
            result.steps.append(
                Step("tool_call", {"name": tc.function.name, "arguments": args})
            )
            result.steps.append(
                Step("tool_result", {"name": tc.function.name, "output": output})
            )
            messages.append(
                {"role": "tool", "tool_call_id": tc.id, "content": output}
            )

    result.answer = "已达最大步数仍未收敛，请把问题拆小一点再问。"
    result.steps.append(Step("answer", {"content": result.answer}))
    return result

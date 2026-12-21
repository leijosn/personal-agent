"""Agent 可调用的工具：全部是纯函数，便于单测，不依赖模型。"""

from __future__ import annotations

import ast
import operator
import os
from datetime import datetime, timedelta, timezone
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent.parent
load_dotenv(ROOT / ".env")

# 默认读公开的示例笔记；设了 NOTES_PATH 就改用私人笔记（可 gitignore，不推到远端）
_env_notes = (os.getenv("NOTES_PATH") or "").strip()
NOTES_PATH = (ROOT / _env_notes) if _env_notes else ROOT / "data" / "notes.md"

# ---------------------------------------------------------------- calc
_OPS = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.FloorDiv: operator.floordiv,
    ast.Mod: operator.mod,
    ast.Pow: operator.pow,
    ast.USub: operator.neg,
    ast.UAdd: operator.pos,
}


def _eval(node: ast.AST) -> float:
    if isinstance(node, ast.Expression):
        return _eval(node.body)
    if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)):
        return node.value
    if isinstance(node, ast.BinOp) and type(node.op) in _OPS:
        if isinstance(node.op, ast.Pow):
            left, right = _eval(node.left), _eval(node.right)
            if abs(right) > 100:
                raise ValueError("指数过大，拒绝计算")
            return _OPS[type(node.op)](left, right)
        return _OPS[type(node.op)](_eval(node.left), _eval(node.right))
    if isinstance(node, ast.UnaryOp) and type(node.op) in _OPS:
        return _OPS[type(node.op)](_eval(node.operand))
    raise ValueError(f"不支持的表达式片段：{type(node).__name__}")


def calc(expression: str) -> str:
    """安全四则运算：只用 ast 白名单，不执行任意代码。"""
    tree = ast.parse(expression, mode="eval")
    return str(_eval(tree))


# ---------------------------------------------------------------- time
def now(tz_offset_hours: float = 8) -> str:
    """返回指定 UTC 偏移的小时制时间，默认东八区。"""
    tz = timezone(timedelta(hours=tz_offset_hours))
    dt = datetime.now(tz)
    return dt.strftime("%Y-%m-%d %H:%M:%S %z (%A)")


# ---------------------------------------------------------------- notes
def search_notes(keyword: str, limit: int = 5) -> str:
    """在 data/notes.md 里按关键词检索，返回命中的行（含行号）。"""
    if not NOTES_PATH.exists():
        return "notes.md 不存在"
    hits = []
    for idx, line in enumerate(NOTES_PATH.read_text(encoding="utf-8").splitlines(), 1):
        if keyword and keyword.lower() in line.lower():
            hits.append(f"L{idx}: {line.strip()}")
        if len(hits) >= limit:
            break
    return "\n".join(hits) if hits else f"没有找到包含「{keyword}」的内容"


# ---------------------------------------------------------------- registry
# 这份 schema 直接喂给模型的 function calling，字段与函数签名保持一致。
TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "calc",
            "description": "计算四则运算表达式，例如 (34+78)/2 或 2**10",
            "parameters": {
                "type": "object",
                "properties": {
                    "expression": {"type": "string", "description": "纯数学表达式，不含变量"}
                },
                "required": ["expression"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "now",
            "description": "获取当前时间，可指定 UTC 偏移小时数，默认 8（东八区）",
            "parameters": {
                "type": "object",
                "properties": {
                    "tz_offset_hours": {
                        "type": "number",
                        "description": "UTC 偏移小时，例如 8、0、-5",
                    }
                },
                "required": [],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "search_notes",
            "description": "在本地笔记 data/notes.md 中按关键词检索内容",
            "parameters": {
                "type": "object",
                "properties": {
                    "keyword": {"type": "string", "description": "要搜索的关键词"},
                    "limit": {"type": "integer", "description": "最多返回条数，默认 5"},
                },
                "required": ["keyword"],
            },
        },
    },
]

REGISTRY = {"calc": calc, "now": now, "search_notes": search_notes}


def call_tool(name: str, arguments: dict) -> str:
    """统一的工具调用入口：未知工具或参数错误都转成字符串返回给模型。"""
    func = REGISTRY.get(name)
    if func is None:
        return f"错误：没有名为 {name} 的工具"
    try:
        return func(**arguments)
    except Exception as exc:  # 工具异常交给模型自己决定怎么补救
        return f"错误：{type(exc).__name__}: {exc}"

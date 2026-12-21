"""工具层单测：不依赖模型、不花钱，CI 里可以直接跑。"""
from app.tools import call_tool, calc, now, search_notes


def test_calc_basic():
    assert calc("(34+78)/2") == "56.0"
    assert calc("2**10") == "1024"


def test_calc_rejects_code():
    out = call_tool("calc", {"expression": "__import__('os').system('echo hi')"})
    assert out.startswith("错误")


def test_now_contains_offset():
    assert "+0800" in now()


def test_search_notes_hits():
    out = search_notes("RAG")
    assert "L" in out and "RAG" in out


def test_search_notes_miss():
    assert "没有找到" in search_notes("绝对不存在的关键词xyz")


def test_unknown_tool():
    assert "没有名为" in call_tool("nope", {})

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent.parent
load_dotenv(ROOT / ".env")


@dataclass(frozen=True)
class Settings:
    provider: str
    api_key: str
    base_url: str
    model: str
    max_steps: int
    max_history: int
    timeout: float
    data_dir: Path


def _env(name: str, default: str = "") -> str:
    return (os.getenv(name) or default).strip()


def get_settings() -> Settings:
    provider = _env("AGENT_PROVIDER", "ollama").lower()

    presets = {
        "ollama": (
            "OLLAMA_API_KEY",  # ollama 不校验 key，openai 客户端要求非空
            "OLLAMA_BASE_URL",
            "OLLAMA_MODEL",
            "http://127.0.0.1:11434/v1",
            "qwen3:4b-instruct-2507-q4_K_M",
        ),
        "gemini": (
            "GEMINI_API_KEY",
            "GEMINI_BASE_URL",
            "GEMINI_MODEL",
            "https://generativelanguage.googleapis.com/v1beta/openai/",
            "gemini-2.5-flash",
        ),
        "groq": (
            "GROQ_API_KEY",
            "GROQ_BASE_URL",
            "GROQ_MODEL",
            "https://api.groq.com/openai/v1",
            "llama-3.3-70b-versatile",
        ),
        "openrouter": (
            "OPENROUTER_API_KEY",
            "OPENROUTER_BASE_URL",
            "OPENROUTER_MODEL",
            "https://openrouter.ai/api/v1",
            "meta-llama/llama-3.3-70b-instruct:free",
        ),
        "openai": (
            "OPENAI_API_KEY",
            "OPENAI_BASE_URL",
            "OPENAI_MODEL",
            "",
            "",
        ),
    }
    if provider not in presets:
        raise RuntimeError(
            f"未知的 AGENT_PROVIDER={provider}，可选：{', '.join(presets)}"
        )

    key_env, base_env, model_env, base_default, model_default = presets[provider]
    api_key = _env(key_env) or ("ollama" if provider == "ollama" else "")
    base_url = _env(base_env, base_default)
    model = _env(model_env, model_default)

    if provider != "ollama" and not api_key:
        raise RuntimeError(f"{provider} 缺少 {key_env}，请在 .env 里填写")
    if not model:
        raise RuntimeError(f"{provider} 缺少模型名（{model_env}）")

    return Settings(
        provider=provider,
        api_key=api_key,
        base_url=base_url,
        model=model,
        max_steps=int(_env("MAX_STEPS", "6")),
        max_history=int(_env("MAX_HISTORY_MESSAGES", "8")),
        timeout=float(_env("REQUEST_TIMEOUT_SECONDS", "120")),
        data_dir=ROOT / "data",
    )

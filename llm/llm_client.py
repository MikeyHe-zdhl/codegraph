"""
OpenAI-compatible LLM 客户端。

这个模块负责读取环境变量，并调用 Chat Completions 风格的 LLM API。
LLM 只是增强能力：没有 API key 或调用失败时，上层模块会自动 fallback。
"""

from __future__ import annotations

import os

import requests
from dotenv import load_dotenv


DEFAULT_OPENAI_BASE_URL = "https://api.openai.com/v1"
DEFAULT_OPENAI_MODEL = "gpt-4o-mini"
DEFAULT_TIMEOUT_SECONDS = 20


def is_llm_configured() -> bool:
    """
    检查是否配置了 LLM API key。

    Returns:
        如果环境变量 OPENAI_API_KEY 存在且非空，返回 True。
    """
    load_dotenv()
    return bool(os.getenv("OPENAI_API_KEY", "").strip())


def call_llm(
    prompt: str,
    system_prompt: str | None = None,
    temperature: float = 0.2,
    max_tokens: int = 800,
) -> str:
    """
    调用 OpenAI-compatible Chat Completions API。

    Args:
        prompt: 用户提示词。
        system_prompt: 可选系统提示词。
        temperature: 生成随机性。
        max_tokens: 最大输出 token 数。

    Returns:
        模型生成的文本。

    Raises:
        RuntimeError: 没有 API key、网络失败、接口失败或响应格式异常时抛出。
    """
    load_dotenv()

    api_key = os.getenv("OPENAI_API_KEY", "").strip()
    if not api_key:
        raise RuntimeError("未检测到 OPENAI_API_KEY，无法调用 LLM API。")

    base_url = os.getenv("OPENAI_BASE_URL", DEFAULT_OPENAI_BASE_URL).strip()
    model = os.getenv("OPENAI_MODEL", DEFAULT_OPENAI_MODEL).strip()
    endpoint = f"{base_url.rstrip('/')}/chat/completions"
    messages = []

    if system_prompt:
        messages.append({"role": "system", "content": system_prompt})

    messages.append({"role": "user", "content": prompt})

    try:
        response = requests.post(
            endpoint,
            headers={
                "Authorization": f"Bearer {api_key}",
                "Content-Type": "application/json",
            },
            json={
                "model": model,
                "messages": messages,
                "temperature": temperature,
                "max_tokens": max_tokens,
            },
            timeout=DEFAULT_TIMEOUT_SECONDS,
        )
        response.raise_for_status()
        data = response.json()
    except requests.RequestException as error:
        raise RuntimeError(f"LLM API 调用失败: {error.__class__.__name__}") from error
    except ValueError as error:
        raise RuntimeError("LLM API 响应不是合法 JSON。") from error

    try:
        content = data["choices"][0]["message"]["content"]
    except (KeyError, IndexError, TypeError) as error:
        raise RuntimeError("LLM API 响应格式不符合预期。") from error

    return content.strip()

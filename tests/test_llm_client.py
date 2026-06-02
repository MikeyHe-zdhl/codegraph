"""LLM 客户端的基础测试。"""

import pytest

from llm import llm_client


def test_is_llm_configured_returns_false_without_api_key(monkeypatch) -> None:
    """没有 API key 时应该返回 False。"""
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)

    assert llm_client.is_llm_configured() is False


def test_call_llm_without_api_key_raises_clear_error(monkeypatch) -> None:
    """没有 API key 时应该抛出清晰错误，且不泄露敏感信息。"""
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)

    with pytest.raises(RuntimeError, match="未检测到 OPENAI_API_KEY") as error:
        llm_client.call_llm("hello")

    assert "Bearer" not in str(error.value)


def test_call_llm_returns_content_when_request_succeeds(monkeypatch) -> None:
    """API 请求成功时应该返回模型文本。"""
    monkeypatch.setenv("OPENAI_API_KEY", "test-key")
    monkeypatch.setenv("OPENAI_BASE_URL", "https://example.com/v1")
    monkeypatch.setenv("OPENAI_MODEL", "test-model")

    class FakeResponse:
        def raise_for_status(self) -> None:
            return None

        def json(self) -> dict:
            return {"choices": [{"message": {"content": "LLM 结果"}}]}

    def fake_post(*args, **kwargs):
        return FakeResponse()

    monkeypatch.setattr(llm_client.requests, "post", fake_post)

    assert llm_client.call_llm("hello") == "LLM 结果"

"""LLM provider wrapper.

Selected via the LLM_PROVIDER env var:
  - "stub"      (default) deterministic, no API key needed — for local dev/tests.
  - "anthropic" calls the Claude API. Requires ANTHROPIC_API_KEY.
  - "openai"    calls the OpenAI API. Requires OPENAI_API_KEY.

Swapping providers is just an env var + API key — no code changes.
"""

import os
from abc import ABC, abstractmethod
from typing import Optional


class LLMClient(ABC):
    @abstractmethod
    def generate(self, system_prompt: str, user_prompt: str) -> str:
        ...


class StubClient(LLMClient):
    """Canned, deterministic output. No network calls, no API key."""

    def generate(self, system_prompt: str, user_prompt: str) -> str:
        return f"[stub draft] {user_prompt.strip()}"


class AnthropicClient(LLMClient):
    def __init__(self, model: str = "claude-sonnet-5"):
        from anthropic import Anthropic

        api_key = os.environ["ANTHROPIC_API_KEY"]
        self._client = Anthropic(api_key=api_key)
        self._model = model

    def generate(self, system_prompt: str, user_prompt: str) -> str:
        response = self._client.messages.create(
            model=self._model,
            max_tokens=300,
            system=system_prompt,
            messages=[{"role": "user", "content": user_prompt}],
        )
        return response.content[0].text.strip()


class OpenAIClient(LLMClient):
    def __init__(self, model: str = "gpt-4o-mini"):
        from openai import OpenAI

        api_key = os.environ["OPENAI_API_KEY"]
        self._client = OpenAI(api_key=api_key)
        self._model = model

    def generate(self, system_prompt: str, user_prompt: str) -> str:
        response = self._client.chat.completions.create(
            model=self._model,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
        )
        return response.choices[0].message.content.strip()


_PROVIDERS = {
    "stub": StubClient,
    "anthropic": AnthropicClient,
    "openai": OpenAIClient,
}


def get_llm_client(provider: Optional[str] = None) -> LLMClient:
    provider = provider or os.environ.get("LLM_PROVIDER", "stub")
    try:
        cls = _PROVIDERS[provider]
    except KeyError:
        raise ValueError(
            f"Unknown LLM_PROVIDER '{provider}'. Choose one of: {', '.join(_PROVIDERS)}"
        )
    return cls()

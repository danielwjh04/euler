"""OpenAI-compatible chat client with a pluggable protocol for tests."""

import json
import os
import urllib.request
from typing import Protocol


class ChatModel(Protocol):
    def complete(self, system: str, user: str) -> tuple[str, dict]: ...


class OpenAICompatClient:
    """Works against any /chat/completions endpoint: OpenAI, Ollama, LM Studio."""

    def __init__(
        self,
        base_url: str | None = None,
        api_key: str | None = None,
        model: str | None = None,
    ) -> None:
        self.base_url = (
            base_url
            or os.environ.get("EULER_JUDGE_BASE_URL", "https://api.openai.com/v1")
        ).rstrip("/")
        self.api_key = api_key or os.environ.get("OPENAI_API_KEY", "")
        self.model = model or os.environ.get("EULER_JUDGE_MODEL", "gpt-4o-mini")

    def complete(self, system: str, user: str) -> tuple[str, dict]:
        payload = {
            "model": self.model,
            "messages": [
                {"role": "system", "content": system},
                {"role": "user", "content": user},
            ],
            "temperature": 0,
        }
        request = urllib.request.Request(
            f"{self.base_url}/chat/completions",
            data=json.dumps(payload).encode(),
            headers={
                "Content-Type": "application/json",
                "Authorization": f"Bearer {self.api_key}",
            },
        )
        with urllib.request.urlopen(request, timeout=120) as response:
            body = json.load(response)
        return body["choices"][0]["message"]["content"], body.get("usage", {})


def judge_configured() -> bool:
    return bool(
        os.environ.get("OPENAI_API_KEY") or os.environ.get("EULER_JUDGE_BASE_URL")
    )

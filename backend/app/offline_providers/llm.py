"""Offline LLM provider implementations with disk caching and retry/backoff.

Supports:
- gemini_free (Google AI Studio / Gemini API)
- groq_free (Groq API)
- ollama_local (Local Ollama server)
- mock (For unit and integration testing)
"""
from __future__ import annotations

import hashlib
import json
import os
import pathlib
import time
import urllib.error
import urllib.parse
import urllib.request
from typing import Any


class DiskCache:
    """On-disk JSON cache keyed by hash(prompt_version + model + section text)."""

    def __init__(self, cache_dir: pathlib.Path | None = None) -> None:
        if cache_dir is None:
            # Default to <repo_root>/.cache
            repo_root = pathlib.Path(__file__).resolve().parent.parent.parent.parent
            cache_dir = repo_root / ".cache"
        self.cache_dir = cache_dir
        self.cache_dir.mkdir(parents=True, exist_ok=True)
        self.cache_file = self.cache_dir / "llm_cache.json"
        self._memory_cache: dict[str, str] = self._load()

    def _load(self) -> dict[str, str]:
        if self.cache_file.exists():
            try:
                with open(self.cache_file, encoding="utf-8") as f:
                    data = json.load(f)
                    if isinstance(data, dict):
                        return {str(k): str(v) for k, v in data.items()}
            except Exception:
                return {}
        return {}

    def _persist(self) -> None:
        try:
            with open(self.cache_file, "w", encoding="utf-8") as f:
                json.dump(self._memory_cache, f, indent=2)
        except Exception:
            pass

    @staticmethod
    def compute_key(prompt_version: str, model: str, section_text: str) -> str:
        payload = f"{prompt_version}:{model}:{section_text}".encode()
        return hashlib.sha256(payload).hexdigest()

    def get(self, prompt_version: str, model: str, section_text: str) -> str | None:
        key = self.compute_key(prompt_version, model, section_text)
        return self._memory_cache.get(key)

    def set(self, prompt_version: str, model: str, section_text: str, response: str) -> None:
        key = self.compute_key(prompt_version, model, section_text)
        self._memory_cache[key] = response
        self._persist()


class BaseOfflineLLM:
    """Base interface for offline script LLM providers."""

    def __init__(self, model_name: str, cache: DiskCache | None = None) -> None:
        self.model_name = model_name
        self.cache = cache or DiskCache()

    def generate(
        self,
        prompt: str,
        section_text: str,
        prompt_version: str = "v1",
        max_retries: int = 3,
        base_delay: float = 1.0,
    ) -> str:
        """Fetch cached response or call _generate_raw with retry/backoff."""
        cached = self.cache.get(prompt_version, self.model_name, section_text)
        if cached is not None:
            return cached

        last_err: Exception | None = None
        for attempt in range(max_retries):
            try:
                result = self._generate_raw(prompt, section_text)
                self.cache.set(prompt_version, self.model_name, section_text, result)
                return result
            except Exception as e:
                last_err = e
                time.sleep(base_delay * (2**attempt))

        raise RuntimeError(f"Provider {self.model_name} failed after {max_retries} attempts: {last_err}")

    def _generate_raw(self, prompt: str, section_text: str) -> str:
        raise NotImplementedError


class GeminiFreeProvider(BaseOfflineLLM):
    """Gemini 1.5 Flash via REST API."""

    def __init__(self, model_name: str = "gemini-1.5-flash", cache: DiskCache | None = None) -> None:
        super().__init__(model_name, cache)
        self.api_key = os.environ.get("GEMINI_API_KEY", "")

    def _generate_raw(self, prompt: str, section_text: str) -> str:
        if not self.api_key:
            raise ValueError("GEMINI_API_KEY environment variable is not set")
        url = (
            f"https://generativelanguage.googleapis.com/v1beta/models/"
            f"{self.model_name}:generateContent?key={self.api_key}"
        )
        payload = {
            "contents": [
                {
                    "parts": [
                        {"text": prompt},
                        {"text": f"\n\n--- SECTION TEXT ---\n{section_text}"},
                    ]
                }
            ],
            "generationConfig": {"temperature": 0.0},
        }
        data = json.dumps(payload).encode("utf-8")
        req = urllib.request.Request(url, data=data, headers={"Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=30) as resp:
            body = json.loads(resp.read().decode("utf-8"))
            return str(body["candidates"][0]["content"]["parts"][0]["text"])


class GroqFreeProvider(BaseOfflineLLM):
    """Groq API."""

    def __init__(self, model_name: str = "llama-3.1-8b-instant", cache: DiskCache | None = None) -> None:
        super().__init__(model_name, cache)
        self.api_key = os.environ.get("GROQ_API_KEY", "")

    def _generate_raw(self, prompt: str, section_text: str) -> str:
        if not self.api_key:
            raise ValueError("GROQ_API_KEY environment variable is not set")
        url = "https://api.groq.com/openai/v1/chat/completions"
        payload = {
            "model": self.model_name,
            "messages": [
                {"role": "system", "content": prompt},
                {"role": "user", "content": section_text},
            ],
            "temperature": 0.0,
            "response_format": {"type": "json_object"},
        }
        data = json.dumps(payload).encode("utf-8")
        req = urllib.request.Request(
            url,
            data=data,
            headers={
                "Content-Type": "application/json",
                "Authorization": f"Bearer {self.api_key}",
            },
        )
        with urllib.request.urlopen(req, timeout=30) as resp:
            body = json.loads(resp.read().decode("utf-8"))
            return str(body["choices"][0]["message"]["content"])


class OllamaLocalProvider(BaseOfflineLLM):
    """Local Ollama instance."""

    def __init__(self, model_name: str = "llama3", cache: DiskCache | None = None) -> None:
        super().__init__(model_name, cache)
        self.base_url = os.environ.get("OLLAMA_BASE_URL", "http://localhost:11434").rstrip("/")

    def _generate_raw(self, prompt: str, section_text: str) -> str:
        url = f"{self.base_url}/api/chat"
        payload = {
            "model": self.model_name,
            "messages": [
                {"role": "system", "content": prompt},
                {"role": "user", "content": section_text},
            ],
            "stream": False,
            "format": "json",
            "options": {"temperature": 0.0},
        }
        data = json.dumps(payload).encode("utf-8")
        req = urllib.request.Request(url, data=data, headers={"Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=60) as resp:
            body = json.loads(resp.read().decode("utf-8"))
            return str(body["message"]["content"])


class MockLLMProvider(BaseOfflineLLM):
    """Mock LLM provider for tests."""

    def __init__(
        self,
        mock_response: str | dict[str, Any] | None = None,
        model_name: str = "mock-model",
        cache: DiskCache | None = None,
    ) -> None:
        super().__init__(model_name, cache)
        self.mock_response = mock_response
        self.call_count = 0

    def set_response(self, response: str | dict[str, Any]) -> None:
        self.mock_response = response

    def _generate_raw(self, prompt: str, section_text: str) -> str:
        self.call_count += 1
        if isinstance(self.mock_response, dict):
            return json.dumps(self.mock_response)
        if isinstance(self.mock_response, str):
            return self.mock_response
        return json.dumps({"rules": [], "documents": [], "unmapped_conditions": []})


def get_offline_llm(
    provider_name: str | None = None,
    cache: DiskCache | None = None,
) -> BaseOfflineLLM:
    """Factory to get configured offline LLM provider."""
    raw_name = provider_name if provider_name is not None else os.environ.get("OFFLINE_LLM_PROVIDER", "")
    name = (raw_name or "").strip().lower()

    if name == "gemini_free":
        return GeminiFreeProvider(cache=cache)
    if name == "groq_free":
        return GroqFreeProvider(cache=cache)
    if name == "ollama_local":
        return OllamaLocalProvider(cache=cache)
    if name == "mock":
        return MockLLMProvider(cache=cache)

    # If no provider is configured, check if env keys exist
    if os.environ.get("GEMINI_API_KEY"):
        return GeminiFreeProvider(cache=cache)
    if os.environ.get("GROQ_API_KEY"):
        return GroqFreeProvider(cache=cache)

    # Fallback to MockLLMProvider when offline / unconfigured
    return MockLLMProvider(cache=cache)

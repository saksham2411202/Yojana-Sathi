"""Offline providers package.

⚠️  IMPORT BOUNDARY — DO NOT IMPORT FROM app.api OR app.services
These providers are used ONLY by offline scripts in /scripts.
They must never be imported from runtime FastAPI code.

The import-boundary test in tests/test_import_boundary.py enforces this.
"""
from app.offline_providers.llm import (
    BaseOfflineLLM,
    DiskCache,
    MockLLMProvider,
    get_offline_llm,
)

__all__ = [
    "BaseOfflineLLM",
    "DiskCache",
    "MockLLMProvider",
    "get_offline_llm",
]


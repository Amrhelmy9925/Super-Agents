"""Shared model configuration for support agents."""

from __future__ import annotations

import os
from pathlib import Path

from agents import OpenAIResponsesModel, set_tracing_disabled
from dotenv import load_dotenv
from openai import AsyncOpenAI

ROOT_DIR = Path(__file__).resolve().parents[2]
load_dotenv(ROOT_DIR / ".env")
# set_tracing_disabled(False)

DEFAULT_BASE_URL = "http://localhost:20128/v1"
DEFAULT_MODEL = "gh/gpt-4o"


def get_model() -> OpenAIResponsesModel:
    """Create the configured Responses API model."""
    client = AsyncOpenAI(
        base_url=os.getenv("MODEL_BASE_URL", DEFAULT_BASE_URL),
        api_key=os.getenv("MODEL_API_KEY", "local-model"),
    )
    return OpenAIResponsesModel(
        model=os.getenv("MODEL_NAME", DEFAULT_MODEL),
        openai_client=client,
    )

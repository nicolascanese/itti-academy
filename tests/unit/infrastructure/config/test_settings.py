"""Tests for the application settings."""

import os
import sys
from unittest.mock import patch

import pytest


# Fixture to run for each test in this module
@pytest.fixture(autouse=True)
def isolated_settings(monkeypatch):
    """
    Fixture to ensure settings are loaded in isolation for each test.
    It unloads the settings module and clears relevant environment variables
    before each test runs.
    """
    # Unload the settings module to force a re-import
    if "itti_academy.infrastructure.config.settings" in sys.modules:
        del sys.modules["itti_academy.infrastructure.config.settings"]

    # Clear all environment variables that might affect the settings
    env_vars = [
        "LLM_API_KEY",
        "MODEL_NAME",
        "LLM_PROVIDER",
        "AWS_REGION_NAME",
        "AWS_ACCESS_KEY_ID",
        "AWS_SECRET_ACCESS_KEY",
        "AWS_SESSION_TOKEN",
        "CONVERSATIONS_BASE_PATH",
        "MEMORY_PATH",
        "PROMPTS_PATH",
        "DATA_PATH",
    ]
    for var in env_vars:
        monkeypatch.delenv(var, raising=False)

    yield

    # Teardown: Unload the settings module again after the test
    if "itti_academy.infrastructure.config.settings" in sys.modules:
        del sys.modules["itti_academy.infrastructure.config.settings"]


def test_settings_load_from_env(monkeypatch):
    """Test that settings are loaded correctly from environment variables."""
    monkeypatch.setenv("LLM_API_KEY", "test_key")  # pragma: allowlist secret
    monkeypatch.setenv("MODEL_NAME", "gpt-4o-mini")
    monkeypatch.setenv("LLM_PROVIDER", "openai")
    monkeypatch.setenv("AWS_REGION_NAME", "test_region")
    monkeypatch.setenv(
        "AWS_ACCESS_KEY_ID", "test_access_key"
    )  # pragma: allowlist secret
    monkeypatch.setenv(
        "AWS_SECRET_ACCESS_KEY", "test_secret_key"
    )  # pragma: allowlist secret
    monkeypatch.setenv(
        "AWS_SESSION_TOKEN", "test_session_token"
    )  # pragma: allowlist secret
    monkeypatch.setenv("CONVERSATIONS_BASE_PATH", "data/conversations")
    monkeypatch.setenv("MEMORY_PATH", "data/memory")
    monkeypatch.setenv("PROMPTS_PATH", "src/agents/prompts")
    monkeypatch.setenv("DATA_PATH", "data")

    from itti_academy.infrastructure.config import settings

    # Verificar que LLM_API_KEY existe pero no su valor específico
    assert settings.LLM_API_KEY is not None
    assert settings.MODEL_NAME == "gpt-4o-mini"
    assert settings.LLM_PROVIDER == "openai"
    assert settings.AWS_REGION_NAME == "test_region"
    assert settings.AWS_ACCESS_KEY_ID == "test_access_key"  # pragma: allowlist secret
    assert settings.AWS_SECRET_ACCESS_KEY is not None
    assert settings.AWS_SESSION_TOKEN is not None
    assert settings.CONVERSATIONS_BASE_PATH == "data/conversations"
    assert settings.MEMORY_PATH == "data/memory"
    assert settings.PROMPTS_PATH == "src/agents/prompts"
    assert "data" in settings.DATA_PATH


def test_settings_default_values(monkeypatch):
    """Test that default values are used when environment variables are not set."""
    # This key is required for the module to load without a ValueError
    monkeypatch.setenv("LLM_API_KEY", "test_key_for_defaults_test")

    # Re-import the settings module
    from itti_academy.infrastructure.config import settings

    assert settings.MODEL_NAME == "gpt-4o-mini"
    assert settings.LLM_PROVIDER == "openai"
    assert settings.CONVERSATIONS_BASE_PATH == "data/conversations"
    assert settings.MEMORY_PATH == "data/memory"
    assert settings.PROMPTS_PATH == "src/agents/prompts"
    assert "data" in settings.DATA_PATH


def test_missing_llm_api_key_raises_error(monkeypatch):
    """Test that a ValueError is raised if LLM_API_KEY is not set."""
    monkeypatch.delenv("LLM_API_KEY", raising=False)
    with pytest.raises(
        ValueError, match="LLM_API_KEY must be configured in environment variables"
    ):
        # Re-import the settings module to trigger the validation
        from itti_academy.infrastructure.config import settings

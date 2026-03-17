"""Tests for the config module."""

import os
from unittest.mock import patch

from app.config import Config, get_config


class TestConfig:
    """Tests for the Config class."""

    def test_default_values(self) -> None:
        with patch.dict(os.environ, {}, clear=True):
            config = Config()
            assert config.default_duration_minutes == 60
            assert config.default_style == "calm dreamy sleep story"
            assert config.default_language == "en"
            assert config.default_orientation == "landscape"
            assert config.tts_max_chars_per_chunk == 8000

    def test_env_override(self) -> None:
        env = {
            "GEMINI_API_KEY": "test-key-123",
            "DEFAULT_DURATION_MINUTES": "30",
            "ENABLE_IMAGE_GENERATION": "false",
        }
        with patch.dict(os.environ, env, clear=True):
            config = Config()
            assert config.gemini_api_key == "test-key-123"
            assert config.default_duration_minutes == 30
            assert config.enable_image_generation is False

    def test_validate_missing_api_key(self) -> None:
        with patch.dict(os.environ, {"GEMINI_API_KEY": ""}, clear=True):
            config = Config()
            issues = config.validate()
            assert any("GEMINI_API_KEY" in i for i in issues)

    def test_validate_youtube_without_secrets(self) -> None:
        env = {
            "ENABLE_YOUTUBE_UPLOAD": "true",
            "YOUTUBE_CLIENT_SECRETS_FILE": "",
        }
        with patch.dict(os.environ, env, clear=True):
            config = Config()
            issues = config.validate()
            assert any("YOUTUBE_CLIENT_SECRETS_FILE" in i for i in issues)

    def test_ensure_output_dirs(self, tmp_path) -> None:  # type: ignore[no-untyped-def]
        env = {"OUTPUT_DIR": str(tmp_path / "test_outputs")}
        with patch.dict(os.environ, env, clear=True):
            config = Config()
            config.ensure_output_dirs()
            assert (config.output_path / "audio").exists()
            assert (config.output_path / "images").exists()
            assert (config.output_path / "video").exists()
            assert (config.output_path / "logs").exists()
            assert (config.output_path / "metadata").exists()


class TestGetConfig:
    """Tests for get_config."""

    def test_returns_config_instance(self) -> None:
        config = get_config()
        assert isinstance(config, Config)

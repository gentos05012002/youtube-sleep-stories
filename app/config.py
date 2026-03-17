"""Configuration module - loads settings from environment variables and .env file."""

import os
from dataclasses import dataclass, field
from pathlib import Path

from dotenv import load_dotenv

# Load .env file from project root
_project_root = Path(__file__).resolve().parent.parent
load_dotenv(_project_root / ".env")


@dataclass
class Config:
    """Application configuration loaded from environment variables."""

    # Gemini API
    gemini_api_key: str = field(default_factory=lambda: os.getenv("GEMINI_API_KEY", ""))
    gemini_text_model: str = field(
        default_factory=lambda: os.getenv("GEMINI_TEXT_MODEL", "gemini-2.0-flash")
    )
    gemini_tts_model: str = field(
        default_factory=lambda: os.getenv("GEMINI_TTS_MODEL", "gemini-2.5-flash-preview-tts")
    )
    gemini_image_model: str = field(
        default_factory=lambda: os.getenv("GEMINI_IMAGE_MODEL", "gemini-2.0-flash-preview-image-generation")
    )

    # Story defaults
    default_topic: str = field(
        default_factory=lambda: os.getenv("DEFAULT_TOPIC", "")
    )
    default_duration_minutes: int = field(
        default_factory=lambda: int(os.getenv("DEFAULT_DURATION_MINUTES", "60"))
    )
    default_style: str = field(
        default_factory=lambda: os.getenv("DEFAULT_STYLE", "calm dreamy sleep story")
    )
    default_language: str = field(
        default_factory=lambda: os.getenv("DEFAULT_LANGUAGE", "en")
    )
    default_orientation: str = field(
        default_factory=lambda: os.getenv("DEFAULT_ORIENTATION", "landscape")
    )

    # Feature flags
    enable_source_collection: bool = field(
        default_factory=lambda: os.getenv("ENABLE_SOURCE_COLLECTION", "false").lower() == "true"
    )
    enable_image_generation: bool = field(
        default_factory=lambda: os.getenv("ENABLE_IMAGE_GENERATION", "true").lower() == "true"
    )
    enable_youtube_upload: bool = field(
        default_factory=lambda: os.getenv("ENABLE_YOUTUBE_UPLOAD", "false").lower() == "true"
    )

    # Output
    output_dir: str = field(
        default_factory=lambda: os.getenv("OUTPUT_DIR", "outputs")
    )

    # TTS
    tts_max_chars_per_chunk: int = field(
        default_factory=lambda: int(os.getenv("TTS_MAX_CHARS_PER_CHUNK", "8000"))
    )

    # YouTube
    youtube_client_secrets_file: str = field(
        default_factory=lambda: os.getenv("YOUTUBE_CLIENT_SECRETS_FILE", "")
    )
    youtube_token_file: str = field(
        default_factory=lambda: os.getenv("YOUTUBE_TOKEN_FILE", "")
    )
    youtube_category_id: str = field(
        default_factory=lambda: os.getenv("YOUTUBE_CATEGORY_ID", "22")
    )
    youtube_privacy_status: str = field(
        default_factory=lambda: os.getenv("YOUTUBE_PRIVACY_STATUS", "private")
    )

    @property
    def output_path(self) -> Path:
        """Return the resolved output directory path."""
        return _project_root / self.output_dir

    def ensure_output_dirs(self) -> None:
        """Create all output subdirectories if they don't exist."""
        for subdir in ("audio", "images", "video", "logs", "metadata"):
            (self.output_path / subdir).mkdir(parents=True, exist_ok=True)

    def validate(self) -> list[str]:
        """Validate configuration. Returns a list of warnings/errors."""
        issues: list[str] = []
        if not self.gemini_api_key:
            issues.append("GEMINI_API_KEY is not set. Story/TTS/image generation will fail.")
        if self.enable_youtube_upload and not self.youtube_client_secrets_file:
            issues.append(
                "ENABLE_YOUTUBE_UPLOAD is true but YOUTUBE_CLIENT_SECRETS_FILE is not set."
            )
        return issues


def get_config() -> Config:
    """Create and return a Config instance."""
    return Config()

"""Utility functions for logging, text processing, and file management."""

import logging
import re
import sys
from datetime import datetime, timezone
from pathlib import Path


def setup_logging(log_dir: Path, level: int = logging.INFO) -> logging.Logger:
    """Configure and return the application logger.

    Args:
        log_dir: Directory to write log files to.
        level: Logging level.

    Returns:
        Configured logger instance.
    """
    log_dir.mkdir(parents=True, exist_ok=True)

    timestamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
    log_file = log_dir / f"pipeline_{timestamp}.log"

    logger = logging.getLogger("sleep_story")
    logger.setLevel(level)

    # Clear existing handlers to avoid duplicates
    logger.handlers.clear()

    # File handler
    file_handler = logging.FileHandler(log_file, encoding="utf-8")
    file_handler.setLevel(level)
    file_fmt = logging.Formatter(
        "%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )
    file_handler.setFormatter(file_fmt)
    logger.addHandler(file_handler)

    # Console handler
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setLevel(level)
    console_fmt = logging.Formatter("%(levelname)-8s | %(message)s")
    console_handler.setFormatter(console_fmt)
    logger.addHandler(console_handler)

    return logger


def split_text_into_chunks(text: str, max_chars: int = 8000) -> list[str]:
    """Split text into chunks for TTS processing.

    Splits on paragraph boundaries when possible, falling back to sentence
    boundaries, then hard character limits.

    Args:
        text: The full text to split.
        max_chars: Maximum characters per chunk.

    Returns:
        List of text chunks.
    """
    if len(text) <= max_chars:
        return [text]

    paragraphs = text.split("\n\n")
    chunks: list[str] = []
    current_chunk = ""

    for paragraph in paragraphs:
        paragraph = paragraph.strip()
        if not paragraph:
            continue

        # If a single paragraph exceeds max_chars, split by sentences
        if len(paragraph) > max_chars:
            sentences = _split_into_sentences(paragraph)
            for sentence in sentences:
                if len(current_chunk) + len(sentence) + 2 > max_chars:
                    if current_chunk.strip():
                        chunks.append(current_chunk.strip())
                    current_chunk = sentence
                else:
                    current_chunk += " " + sentence if current_chunk else sentence
        elif len(current_chunk) + len(paragraph) + 4 > max_chars:
            if current_chunk.strip():
                chunks.append(current_chunk.strip())
            current_chunk = paragraph
        else:
            current_chunk += "\n\n" + paragraph if current_chunk else paragraph

    if current_chunk.strip():
        chunks.append(current_chunk.strip())

    return chunks


def _split_into_sentences(text: str) -> list[str]:
    """Split text into sentences using regex.

    Args:
        text: The text to split.

    Returns:
        List of sentences.
    """
    sentences = re.split(r"(?<=[.!?])\s+", text)
    return [s.strip() for s in sentences if s.strip()]


def generate_run_id() -> str:
    """Generate a unique run identifier based on the current timestamp.

    Returns:
        A run ID string like '20260317_061500'.
    """
    return datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")


def word_count(text: str) -> int:
    """Count the number of words in a text.

    Args:
        text: The text to count words in.

    Returns:
        Word count.
    """
    return len(text.split())


def sanitize_filename(name: str) -> str:
    """Sanitize a string for use as a filename.

    Args:
        name: The string to sanitize.

    Returns:
        A safe filename string.
    """
    safe = re.sub(r"[^\w\s-]", "", name)
    safe = re.sub(r"[\s]+", "_", safe)
    return safe[:100].strip("_").lower()

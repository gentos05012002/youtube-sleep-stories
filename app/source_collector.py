"""Optional source collector for public-domain inspiration material.

This module provides a lightweight way to fetch public-domain text snippets
that can serve as thematic inspiration for story generation. The pipeline
works perfectly without this — it is entirely optional.
"""

import logging
from dataclasses import dataclass

import requests

logger = logging.getLogger("sleep_story")

# A small curated list of public-domain works available via Project Gutenberg
# that have calming / dreamy themes suitable for sleep story inspiration.
_GUTENBERG_SOURCES: list[dict[str, str]] = [
    {
        "title": "Grimm's Fairy Tales",
        "url": "https://www.gutenberg.org/cache/epub/2591/pg2591.txt",
    },
    {
        "title": "Aesop's Fables",
        "url": "https://www.gutenberg.org/cache/epub/11339/pg11339.txt",
    },
    {
        "title": "Andersen's Fairy Tales",
        "url": "https://www.gutenberg.org/cache/epub/1597/pg1597.txt",
    },
]


@dataclass
class InspirationSnippet:
    """A short snippet of public-domain text for inspiration."""

    title: str
    text: str
    source_url: str


def collect_inspiration(topic: str = "", max_length: int = 2000) -> str:
    """Fetch a short public-domain text snippet for thematic inspiration.

    This function tries to retrieve text from Project Gutenberg. If it fails
    for any reason, it returns an empty string — the pipeline continues
    without inspiration.

    Args:
        topic: Optional topic to help select a relevant source (unused for now).
        max_length: Maximum character length of the returned snippet.

    Returns:
        A short text snippet, or empty string on failure.
    """
    for source in _GUTENBERG_SOURCES:
        try:
            snippet = _fetch_gutenberg_snippet(source["url"], max_length)
            if snippet:
                logger.info(
                    "Collected inspiration from '%s' (%d chars)",
                    source["title"],
                    len(snippet),
                )
                return snippet
        except Exception:
            logger.warning(
                "Failed to fetch from '%s', trying next source.",
                source["title"],
                exc_info=True,
            )

    logger.info("No inspiration sources available. Proceeding without.")
    return ""


def _fetch_gutenberg_snippet(url: str, max_length: int) -> str:
    """Download and extract a clean snippet from a Gutenberg text.

    Args:
        url: The URL to the plain-text file.
        max_length: Max characters to return.

    Returns:
        A cleaned text snippet.
    """
    response = requests.get(url, timeout=30)
    response.raise_for_status()

    text = response.text

    # Skip Gutenberg header/footer boilerplate
    start_marker = "*** START OF"
    end_marker = "*** END OF"

    start_idx = text.find(start_marker)
    if start_idx != -1:
        start_idx = text.index("\n", start_idx) + 1
    else:
        start_idx = 0

    end_idx = text.find(end_marker)
    if end_idx == -1:
        end_idx = len(text)

    body = text[start_idx:end_idx].strip()

    # Take a chunk from roughly the middle to avoid preambles
    mid = len(body) // 3
    snippet = body[mid : mid + max_length]

    # Trim to the last full sentence
    last_period = snippet.rfind(".")
    if last_period > 0:
        snippet = snippet[: last_period + 1]

    return snippet.strip()

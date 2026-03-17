"""Story generation module using Google Gemini API."""

import json
import logging

from google import genai

from app.config import Config
from app.prompts import (
    story_continuation_prompt,
    story_generation_prompt,
    story_topic_prompt,
    youtube_metadata_prompt,
)
from app.utils import word_count

logger = logging.getLogger("sleep_story")


def _get_client(config: Config) -> genai.Client:
    """Create a Gemini API client.

    Args:
        config: Application configuration.

    Returns:
        A configured genai Client.
    """
    return genai.Client(api_key=config.gemini_api_key)


def generate_topic(config: Config) -> str:
    """Generate a random sleep story topic using Gemini.

    If a default topic is configured, returns that instead.

    Args:
        config: Application configuration.

    Returns:
        A topic string.
    """
    if config.default_topic:
        logger.info("Using configured topic: %s", config.default_topic)
        return config.default_topic

    logger.info("Generating a random topic via Gemini...")
    client = _get_client(config)
    response = client.models.generate_content(
        model=config.gemini_text_model,
        contents=story_topic_prompt(),
    )
    topic = response.text.strip().strip('"').strip("'")
    logger.info("Generated topic: %s", topic)
    return topic


def generate_story(
    config: Config,
    topic: str,
    inspiration: str = "",
) -> str:
    """Generate the full sleep story text.

    If the initial generation is too short, continuation prompts are used
    to reach the target word count.

    Args:
        config: Application configuration.
        topic: The story topic.
        inspiration: Optional public-domain inspiration text.

    Returns:
        The full story text.
    """
    target_words = config.default_duration_minutes * 130
    min_words = int(target_words * 0.8)

    logger.info(
        "Generating story — topic='%s', target=%d words, style='%s'",
        topic,
        target_words,
        config.default_style,
    )

    client = _get_client(config)

    # Initial generation
    prompt = story_generation_prompt(
        topic=topic,
        duration_minutes=config.default_duration_minutes,
        style=config.default_style,
        language=config.default_language,
        inspiration=inspiration,
    )

    response = client.models.generate_content(
        model=config.gemini_text_model,
        contents=prompt,
    )
    story = response.text.strip()
    logger.info("Initial generation: %d words", word_count(story))

    # Continue generating if the story is too short
    max_continuations = 10
    attempts = 0

    while word_count(story) < min_words and attempts < max_continuations:
        attempts += 1
        remaining = target_words - word_count(story)
        logger.info(
            "Story too short (%d words). Continuation %d — requesting ~%d more words.",
            word_count(story),
            attempts,
            remaining,
        )

        cont_prompt = story_continuation_prompt(
            topic=topic,
            previous_text=story,
            remaining_words=remaining,
            style=config.default_style,
        )
        cont_response = client.models.generate_content(
            model=config.gemini_text_model,
            contents=cont_prompt,
        )
        continuation = cont_response.text.strip()
        story = story + "\n\n" + continuation
        logger.info("Total words after continuation: %d", word_count(story))

    logger.info("Final story length: %d words", word_count(story))
    return story


def generate_youtube_metadata(
    config: Config,
    topic: str,
    story_text: str,
) -> dict[str, str]:
    """Generate YouTube metadata (title, description, tags).

    Args:
        config: Application configuration.
        topic: The story topic.
        story_text: The full story text (an excerpt is used in the prompt).

    Returns:
        Dict with keys 'title', 'description', 'tags'.
    """
    logger.info("Generating YouTube metadata...")
    client = _get_client(config)

    prompt = youtube_metadata_prompt(topic, story_text[:500])
    response = client.models.generate_content(
        model=config.gemini_text_model,
        contents=prompt,
    )
    raw = response.text.strip()
    return _parse_metadata(raw)


def _parse_metadata(raw: str) -> dict[str, str]:
    """Parse the structured metadata response from Gemini.

    Args:
        raw: Raw text response.

    Returns:
        Parsed metadata dict.
    """
    metadata: dict[str, str] = {
        "title": "Sleep Story - Calm Bedtime Tale",
        "description": "A soothing AI-generated sleep story for relaxation and deep sleep.",
        "tags": "sleep story,bedtime story,relaxation,deep sleep,calm narration",
    }

    for line in raw.split("\n"):
        line = line.strip()
        if line.upper().startswith("TITLE:"):
            metadata["title"] = line.split(":", 1)[1].strip()
        elif line.upper().startswith("DESCRIPTION:"):
            metadata["description"] = line.split(":", 1)[1].strip()
        elif line.upper().startswith("TAGS:"):
            metadata["tags"] = line.split(":", 1)[1].strip()

    # If description spans multiple lines after DESCRIPTION:, capture them
    in_desc = False
    desc_lines: list[str] = []
    for line in raw.split("\n"):
        stripped = line.strip()
        if stripped.upper().startswith("DESCRIPTION:"):
            desc_lines.append(stripped.split(":", 1)[1].strip())
            in_desc = True
        elif stripped.upper().startswith("TAGS:"):
            in_desc = False
        elif in_desc and stripped:
            desc_lines.append(stripped)

    if desc_lines:
        metadata["description"] = "\n".join(desc_lines)

    return metadata

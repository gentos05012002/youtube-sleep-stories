"""Tests for the prompts module."""

from app.prompts import (
    image_prompts_prompt,
    story_continuation_prompt,
    story_generation_prompt,
    story_topic_prompt,
    youtube_metadata_prompt,
)


class TestStoryTopicPrompt:
    """Tests for story_topic_prompt."""

    def test_returns_nonempty_string(self) -> None:
        result = story_topic_prompt()
        assert isinstance(result, str)
        assert len(result) > 10


class TestStoryGenerationPrompt:
    """Tests for story_generation_prompt."""

    def test_includes_topic(self) -> None:
        result = story_generation_prompt("moonlit forest")
        assert "moonlit forest" in result

    def test_includes_word_count(self) -> None:
        result = story_generation_prompt("test", duration_minutes=30)
        # 30 * 130 = 3900
        assert "3900" in result

    def test_includes_style(self) -> None:
        result = story_generation_prompt("test", style="whispery lullaby")
        assert "whispery lullaby" in result

    def test_includes_inspiration_when_provided(self) -> None:
        result = story_generation_prompt("test", inspiration="Once upon a time...")
        assert "Once upon a time" in result
        assert "public-domain" in result

    def test_no_inspiration_block_when_empty(self) -> None:
        result = story_generation_prompt("test", inspiration="")
        assert "public-domain" not in result


class TestStoryContinuationPrompt:
    """Tests for story_continuation_prompt."""

    def test_includes_previous_text(self) -> None:
        result = story_continuation_prompt("forest", "...and the owl hooted softly.", 1000)
        assert "owl hooted softly" in result

    def test_includes_remaining_words(self) -> None:
        result = story_continuation_prompt("forest", "text", 2000)
        assert "2000" in result


class TestImagePromptsPrompt:
    """Tests for image_prompts_prompt."""

    def test_includes_topic(self) -> None:
        result = image_prompts_prompt("starlit meadow")
        assert "starlit meadow" in result

    def test_includes_num_images(self) -> None:
        result = image_prompts_prompt("test", num_images=8)
        assert "8" in result


class TestYoutubeMetadataPrompt:
    """Tests for youtube_metadata_prompt."""

    def test_includes_topic(self) -> None:
        result = youtube_metadata_prompt("ocean waves", "The waves rolled gently...")
        assert "ocean waves" in result

    def test_includes_excerpt(self) -> None:
        result = youtube_metadata_prompt("test", "A gentle breeze blew...")
        assert "gentle breeze" in result

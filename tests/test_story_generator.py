"""Tests for the story generator module."""

from app.story_generator import _parse_metadata


class TestParseMetadata:
    """Tests for _parse_metadata."""

    def test_parses_standard_format(self) -> None:
        raw = (
            "TITLE: A Peaceful Night Under the Stars\n"
            "DESCRIPTION: A soothing bedtime story about stargazing.\n"
            "This AI-generated tale will help you drift off to sleep.\n"
            "TAGS: sleep story, bedtime, stars, relaxation, calm"
        )
        result = _parse_metadata(raw)
        assert result["title"] == "A Peaceful Night Under the Stars"
        assert "stargazing" in result["description"]
        assert "sleep story" in result["tags"]

    def test_falls_back_to_defaults(self) -> None:
        raw = "Some random text without the expected format."
        result = _parse_metadata(raw)
        assert result["title"] == "Sleep Story - Calm Bedtime Tale"
        assert "description" in result
        assert "tags" in result

    def test_multiline_description(self) -> None:
        raw = (
            "TITLE: Test\n"
            "DESCRIPTION: Line one.\n"
            "Line two.\n"
            "Line three.\n"
            "TAGS: tag1, tag2"
        )
        result = _parse_metadata(raw)
        assert "Line one" in result["description"]
        assert "Line two" in result["description"]
        assert "Line three" in result["description"]

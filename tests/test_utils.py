"""Tests for the utils module."""

from app.utils import (
    generate_run_id,
    sanitize_filename,
    split_text_into_chunks,
    word_count,
)


class TestSplitTextIntoChunks:
    """Tests for split_text_into_chunks."""

    def test_short_text_returns_single_chunk(self) -> None:
        text = "This is a short text."
        result = split_text_into_chunks(text, max_chars=100)
        assert result == [text]

    def test_splits_on_paragraph_boundaries(self) -> None:
        paragraphs = ["Paragraph one. " * 20, "Paragraph two. " * 20]
        text = "\n\n".join(paragraphs)
        result = split_text_into_chunks(text, max_chars=400)
        assert len(result) >= 2
        for chunk in result:
            assert len(chunk) <= 400

    def test_handles_empty_text(self) -> None:
        result = split_text_into_chunks("", max_chars=100)
        assert result == [""]

    def test_long_single_paragraph_splits_by_sentence(self) -> None:
        text = "This is a sentence. " * 100
        result = split_text_into_chunks(text, max_chars=200)
        assert len(result) > 1
        for chunk in result:
            assert len(chunk) <= 200

    def test_exact_max_chars(self) -> None:
        text = "A" * 100
        result = split_text_into_chunks(text, max_chars=100)
        assert result == [text]


class TestWordCount:
    """Tests for word_count."""

    def test_basic(self) -> None:
        assert word_count("one two three") == 3

    def test_empty(self) -> None:
        assert word_count("") == 0

    def test_multiline(self) -> None:
        assert word_count("hello\nworld\nfoo") == 3


class TestSanitizeFilename:
    """Tests for sanitize_filename."""

    def test_removes_special_chars(self) -> None:
        result = sanitize_filename("Hello, World! @#$%")
        assert result == "hello_world"

    def test_replaces_spaces_with_underscores(self) -> None:
        result = sanitize_filename("my file name")
        assert result == "my_file_name"

    def test_truncates_long_names(self) -> None:
        result = sanitize_filename("a" * 200)
        assert len(result) <= 100

    def test_empty_string(self) -> None:
        result = sanitize_filename("")
        assert result == ""


class TestGenerateRunId:
    """Tests for generate_run_id."""

    def test_format(self) -> None:
        run_id = generate_run_id()
        # Should be in format YYYYMMDD_HHMMSS
        assert len(run_id) == 15
        assert run_id[8] == "_"

    def test_uniqueness(self) -> None:
        import time
        id1 = generate_run_id()
        time.sleep(1.1)
        id2 = generate_run_id()
        assert id1 != id2

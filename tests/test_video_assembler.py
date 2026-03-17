"""Tests for the video assembler module."""

import wave
from pathlib import Path

from app.video_assembler import _get_audio_duration, _write_concat_file


class TestGetAudioDuration:
    """Tests for _get_audio_duration."""

    def test_wav_duration(self, tmp_path: Path) -> None:
        # Create a 2-second WAV file
        wav_path = tmp_path / "test.wav"
        sample_rate = 24000
        duration_seconds = 2
        num_frames = sample_rate * duration_seconds

        with wave.open(str(wav_path), "wb") as wf:
            wf.setnchannels(1)
            wf.setsampwidth(2)
            wf.setframerate(sample_rate)
            wf.writeframes(b"\x00\x00" * num_frames)

        result = _get_audio_duration(wav_path)
        assert abs(result - 2.0) < 0.01


class TestWriteConcatFile:
    """Tests for _write_concat_file."""

    def test_creates_concat_file(self, tmp_path: Path) -> None:
        img1 = tmp_path / "img1.png"
        img2 = tmp_path / "img2.png"
        img1.touch()
        img2.touch()

        concat_path = tmp_path / "concat.txt"
        _write_concat_file(concat_path, [img1, img2], 30.0)

        content = concat_path.read_text()
        assert "file '" in content
        assert "duration 30.00" in content
        # Last image should be repeated
        lines = [l for l in content.strip().split("\n") if l.startswith("file")]
        assert len(lines) == 3  # 2 images + 1 repeat of last

    def test_empty_images_list(self, tmp_path: Path) -> None:
        concat_path = tmp_path / "concat.txt"
        _write_concat_file(concat_path, [], 30.0)
        content = concat_path.read_text()
        assert content.strip() == ""

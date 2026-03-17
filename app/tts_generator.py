"""Text-to-Speech generation module using Google Gemini TTS."""

import logging
import struct
import wave
from pathlib import Path

from google import genai
from google.genai import types

from app.config import Config
from app.utils import split_text_into_chunks

logger = logging.getLogger("sleep_story")


def generate_tts_audio(
    config: Config,
    story_text: str,
    output_dir: Path,
    run_id: str,
) -> Path:
    """Generate TTS audio from the story text.

    Splits text into chunks, generates audio for each chunk, and merges
    them into a single WAV file.

    Args:
        config: Application configuration.
        story_text: The full story text.
        output_dir: Directory to save audio files.
        run_id: Unique run identifier for file naming.

    Returns:
        Path to the final merged audio file.
    """
    output_dir.mkdir(parents=True, exist_ok=True)

    chunks = split_text_into_chunks(story_text, config.tts_max_chars_per_chunk)
    logger.info("Split story into %d TTS chunks", len(chunks))

    client = genai.Client(api_key=config.gemini_api_key)
    chunk_files: list[Path] = []

    for i, chunk in enumerate(chunks):
        chunk_path = output_dir / f"{run_id}_chunk_{i:03d}.wav"
        logger.info(
            "Generating TTS for chunk %d/%d (%d chars)...",
            i + 1,
            len(chunks),
            len(chunk),
        )

        try:
            response = client.models.generate_content(
                model=config.gemini_tts_model,
                contents=chunk,
                config=types.GenerateContentConfig(
                    response_modalities=["AUDIO"],
                    speech_config=types.SpeechConfig(
                        voice_config=types.VoiceConfig(
                            prebuilt_voice_config=types.PrebuiltVoiceConfig(
                                voice_name="Kore",
                            )
                        )
                    ),
                ),
            )

            audio_data = response.candidates[0].content.parts[0].inline_data.data
            _save_wav(audio_data, chunk_path)
            chunk_files.append(chunk_path)
            logger.info("Saved chunk audio: %s", chunk_path.name)

        except Exception:
            logger.error("Failed to generate TTS for chunk %d", i + 1, exc_info=True)
            raise

    # Merge all chunk files
    merged_path = output_dir / f"{run_id}_master.wav"
    _merge_wav_files(chunk_files, merged_path)
    logger.info("Merged %d chunks into: %s", len(chunk_files), merged_path.name)

    return merged_path


def _save_wav(
    pcm_data: bytes,
    output_path: Path,
    sample_rate: int = 24000,
    channels: int = 1,
    sample_width: int = 2,
) -> None:
    """Save raw PCM audio data as a WAV file.

    Args:
        pcm_data: Raw PCM audio bytes.
        output_path: Path to write the WAV file.
        sample_rate: Audio sample rate in Hz.
        channels: Number of audio channels.
        sample_width: Sample width in bytes.
    """
    with wave.open(str(output_path), "wb") as wf:
        wf.setnchannels(channels)
        wf.setsampwidth(sample_width)
        wf.setframerate(sample_rate)
        wf.writeframes(pcm_data)


def _merge_wav_files(input_files: list[Path], output_path: Path) -> None:
    """Merge multiple WAV files into a single WAV file.

    All input files must have the same audio parameters.

    Args:
        input_files: List of WAV file paths to merge.
        output_path: Path to write the merged WAV file.
    """
    if not input_files:
        raise ValueError("No audio files to merge.")

    if len(input_files) == 1:
        import shutil
        shutil.copy2(input_files[0], output_path)
        return

    # Read parameters from the first file
    with wave.open(str(input_files[0]), "rb") as first:
        params = first.getparams()

    with wave.open(str(output_path), "wb") as out:
        out.setparams(params)
        for fpath in input_files:
            with wave.open(str(fpath), "rb") as inp:
                out.writeframes(inp.readframes(inp.getnframes()))

    logger.info("Merged audio duration: %.1f seconds", _get_wav_duration(output_path))


def _get_wav_duration(wav_path: Path) -> float:
    """Get the duration of a WAV file in seconds.

    Args:
        wav_path: Path to the WAV file.

    Returns:
        Duration in seconds.
    """
    with wave.open(str(wav_path), "rb") as wf:
        frames = wf.getnframes()
        rate = wf.getframerate()
        return frames / rate

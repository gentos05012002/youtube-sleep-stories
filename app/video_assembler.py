"""Video assembly module — combines audio and images into a final MP4 using ffmpeg."""

import logging
import subprocess
import wave
from pathlib import Path

from app.config import Config

logger = logging.getLogger("sleep_story")


def assemble_video(
    config: Config,
    audio_path: Path,
    image_paths: list[Path],
    output_dir: Path,
    run_id: str,
) -> Path:
    """Assemble the final MP4 video from audio and background images.

    Creates a slideshow from the images, cross-fading between them, and
    overlays the narration audio.

    Args:
        config: Application configuration.
        audio_path: Path to the master audio WAV file.
        image_paths: List of paths to background images.
        output_dir: Directory to save the video.
        run_id: Unique run identifier.

    Returns:
        Path to the final MP4 file.
    """
    output_dir.mkdir(parents=True, exist_ok=True)
    output_path = output_dir / f"{run_id}_sleep_story.mp4"

    audio_duration = _get_audio_duration(audio_path)
    logger.info("Audio duration: %.1f seconds", audio_duration)

    if not image_paths:
        raise ValueError("No images available for video assembly.")

    # Calculate how long each image should be displayed
    image_duration = audio_duration / len(image_paths)
    logger.info(
        "Using %d images, %.1f seconds each", len(image_paths), image_duration
    )

    # Build the ffmpeg concat input file
    concat_file = output_dir / f"{run_id}_concat.txt"
    _write_concat_file(concat_file, image_paths, image_duration)

    # Determine resolution
    if config.default_orientation == "portrait":
        scale = "1080:1920"
    else:
        scale = "1920:1080"

    # Build ffmpeg command
    cmd = [
        "ffmpeg",
        "-y",  # overwrite output
        "-f", "concat",
        "-safe", "0",
        "-i", str(concat_file),
        "-i", str(audio_path),
        "-vf", f"scale={scale}:force_original_aspect_ratio=decrease,pad={scale}:(ow-iw)/2:(oh-ih)/2,format=yuv420p",
        "-c:v", "libx264",
        "-preset", "medium",
        "-crf", "23",
        "-c:a", "aac",
        "-b:a", "192k",
        "-ar", "44100",
        "-shortest",
        "-movflags", "+faststart",
        str(output_path),
    ]

    logger.info("Running ffmpeg to assemble video...")
    logger.debug("ffmpeg command: %s", " ".join(cmd))

    result = subprocess.run(
        cmd,
        capture_output=True,
        text=True,
        timeout=3600,  # 1 hour timeout for long videos
    )

    if result.returncode != 0:
        logger.error("ffmpeg stderr:\n%s", result.stderr)
        raise RuntimeError(f"ffmpeg failed with return code {result.returncode}")

    # Clean up concat file
    concat_file.unlink(missing_ok=True)

    file_size_mb = output_path.stat().st_size / (1024 * 1024)
    logger.info("Video assembled: %s (%.1f MB)", output_path.name, file_size_mb)

    return output_path


def _get_audio_duration(audio_path: Path) -> float:
    """Get the duration of an audio file in seconds.

    Supports WAV files directly. For other formats, uses ffprobe.

    Args:
        audio_path: Path to the audio file.

    Returns:
        Duration in seconds.
    """
    if audio_path.suffix.lower() == ".wav":
        with wave.open(str(audio_path), "rb") as wf:
            return wf.getnframes() / wf.getframerate()

    # Fallback: use ffprobe
    cmd = [
        "ffprobe",
        "-v", "error",
        "-show_entries", "format=duration",
        "-of", "default=noprint_wrappers=1:nokey=1",
        str(audio_path),
    ]
    result = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
    return float(result.stdout.strip())


def _write_concat_file(
    concat_path: Path,
    image_paths: list[Path],
    duration_per_image: float,
) -> None:
    """Write an ffmpeg concat demuxer input file.

    Args:
        concat_path: Path to write the concat file.
        image_paths: List of image file paths.
        duration_per_image: Duration to display each image in seconds.
    """
    with open(concat_path, "w", encoding="utf-8") as f:
        for img_path in image_paths:
            # Escape single quotes in file paths
            escaped = str(img_path.resolve()).replace("'", "'\\''")
            f.write(f"file '{escaped}'\n")
            f.write(f"duration {duration_per_image:.2f}\n")
        # Repeat the last image to avoid ffmpeg concat truncation
        if image_paths:
            escaped = str(image_paths[-1].resolve()).replace("'", "'\\''")
            f.write(f"file '{escaped}'\n")

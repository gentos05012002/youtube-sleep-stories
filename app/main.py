"""Main pipeline orchestrator and CLI entry point."""

import argparse
import json
import logging
import sys
from pathlib import Path

from app.config import Config, get_config
from app.image_generator import generate_images
from app.source_collector import collect_inspiration
from app.story_generator import generate_story, generate_topic, generate_youtube_metadata
from app.tts_generator import generate_tts_audio
from app.utils import generate_run_id, setup_logging
from app.video_assembler import assemble_video
from app.youtube_uploader import upload_to_youtube

logger = logging.getLogger("sleep_story")


def run_pipeline(
    config: Config | None = None,
    topic: str = "",
    duration_minutes: int | None = None,
    style: str = "",
    orientation: str = "",
    enable_images: bool | None = None,
    enable_youtube: bool | None = None,
) -> dict[str, str]:
    """Run the full sleep story generation pipeline.

    Args:
        config: Optional Config override. Uses get_config() if None.
        topic: Story topic. Auto-generated if empty.
        duration_minutes: Override for default duration.
        style: Override for default style.
        orientation: Override for default orientation.
        enable_images: Override for image generation flag.
        enable_youtube: Override for YouTube upload flag.

    Returns:
        Dict with paths and metadata for all generated artifacts.
    """
    if config is None:
        config = get_config()

    # Apply overrides
    if duration_minutes is not None:
        config.default_duration_minutes = duration_minutes
    if style:
        config.default_style = style
    if orientation:
        config.default_orientation = orientation
    if enable_images is not None:
        config.enable_image_generation = enable_images
    if enable_youtube is not None:
        config.enable_youtube_upload = enable_youtube

    config.ensure_output_dirs()
    run_id = generate_run_id()

    log_dir = config.output_path / "logs"
    setup_logging(log_dir)

    logger.info("=" * 60)
    logger.info("Sleep Story Pipeline — Run ID: %s", run_id)
    logger.info("=" * 60)

    # Validate config
    issues = config.validate()
    for issue in issues:
        logger.warning("Config: %s", issue)

    results: dict[str, str] = {"run_id": run_id}

    # Step 1: Choose or generate topic
    if not topic:
        topic = generate_topic(config)
    results["topic"] = topic
    logger.info("Topic: %s", topic)

    # Step 2: Optionally collect inspiration
    inspiration = ""
    if config.enable_source_collection:
        logger.info("Collecting public-domain inspiration...")
        inspiration = collect_inspiration(topic)

    # Step 3: Generate story
    logger.info("Generating story...")
    story_text = generate_story(config, topic, inspiration)
    story_path = config.output_path / "metadata" / f"{run_id}_story.txt"
    story_path.write_text(story_text, encoding="utf-8")
    results["story_file"] = str(story_path)
    logger.info("Story saved to: %s", story_path)

    # Step 4: Generate TTS audio
    logger.info("Generating TTS audio...")
    audio_dir = config.output_path / "audio"
    audio_path = generate_tts_audio(config, story_text, audio_dir, run_id)
    results["audio_file"] = str(audio_path)

    # Step 5: Generate images
    logger.info("Generating background images...")
    image_dir = config.output_path / "images"
    image_paths = generate_images(config, topic, image_dir, run_id)
    results["image_count"] = str(len(image_paths))

    # Step 6: Assemble video
    logger.info("Assembling video...")
    video_dir = config.output_path / "video"
    video_path = assemble_video(config, audio_path, image_paths, video_dir, run_id)
    results["video_file"] = str(video_path)

    # Step 7: Generate YouTube metadata
    logger.info("Generating YouTube metadata...")
    metadata = generate_youtube_metadata(config, topic, story_text)
    metadata_path = config.output_path / "metadata" / f"{run_id}_metadata.json"
    metadata_path.write_text(json.dumps(metadata, indent=2), encoding="utf-8")
    results["metadata_file"] = str(metadata_path)
    results["title"] = metadata.get("title", "")

    # Step 8: Optionally upload to YouTube
    if config.enable_youtube_upload:
        logger.info("Uploading to YouTube...")
        video_id = upload_to_youtube(config, video_path, metadata)
        if video_id:
            results["youtube_video_id"] = video_id
            results["youtube_url"] = f"https://youtu.be/{video_id}"

    logger.info("=" * 60)
    logger.info("Pipeline complete! Run ID: %s", run_id)
    logger.info("Video: %s", results.get("video_file", "N/A"))
    logger.info("=" * 60)

    return results


# ---------------------------------------------------------------------------
# Individual step functions for CLI
# ---------------------------------------------------------------------------


def cmd_generate_story(args: argparse.Namespace) -> None:
    """CLI handler: generate story text only."""
    config = get_config()
    config.ensure_output_dirs()
    run_id = generate_run_id()
    setup_logging(config.output_path / "logs")

    topic = args.topic or generate_topic(config)
    inspiration = ""
    if config.enable_source_collection:
        inspiration = collect_inspiration(topic)

    if args.duration:
        config.default_duration_minutes = args.duration
    if args.style:
        config.default_style = args.style

    story_text = generate_story(config, topic, inspiration)
    story_path = config.output_path / "metadata" / f"{run_id}_story.txt"
    story_path.write_text(story_text, encoding="utf-8")
    print(f"Story saved to: {story_path}")


def cmd_generate_audio(args: argparse.Namespace) -> None:
    """CLI handler: generate TTS audio from a story file."""
    config = get_config()
    config.ensure_output_dirs()
    run_id = generate_run_id()
    setup_logging(config.output_path / "logs")

    story_path = Path(args.story_file)
    if not story_path.exists():
        print(f"Error: Story file not found: {story_path}")
        sys.exit(1)

    story_text = story_path.read_text(encoding="utf-8")
    audio_dir = config.output_path / "audio"
    audio_path = generate_tts_audio(config, story_text, audio_dir, run_id)
    print(f"Audio saved to: {audio_path}")


def cmd_generate_images(args: argparse.Namespace) -> None:
    """CLI handler: generate background images."""
    config = get_config()
    config.ensure_output_dirs()
    run_id = generate_run_id()
    setup_logging(config.output_path / "logs")

    topic = args.topic or "peaceful dreamscape"
    image_dir = config.output_path / "images"
    num = args.num_images or 12

    image_paths = generate_images(config, topic, image_dir, run_id, num)
    print(f"Generated {len(image_paths)} images in: {image_dir}")


def cmd_build_video(args: argparse.Namespace) -> None:
    """CLI handler: assemble video from audio and images."""
    config = get_config()
    config.ensure_output_dirs()
    run_id = generate_run_id()
    setup_logging(config.output_path / "logs")

    audio_path = Path(args.audio_file)
    if not audio_path.exists():
        print(f"Error: Audio file not found: {audio_path}")
        sys.exit(1)

    image_dir = Path(args.image_dir)
    if not image_dir.exists():
        print(f"Error: Image directory not found: {image_dir}")
        sys.exit(1)

    image_paths = sorted(image_dir.glob("*.png"))
    if not image_paths:
        print("Error: No PNG images found in image directory.")
        sys.exit(1)

    if args.orientation:
        config.default_orientation = args.orientation

    video_dir = config.output_path / "video"
    video_path = assemble_video(config, audio_path, image_paths, video_dir, run_id)
    print(f"Video saved to: {video_path}")


def cmd_upload_youtube(args: argparse.Namespace) -> None:
    """CLI handler: upload a video to YouTube."""
    config = get_config()
    config.enable_youtube_upload = True
    setup_logging(config.output_path / "logs")

    video_path = Path(args.video_file)
    if not video_path.exists():
        print(f"Error: Video file not found: {video_path}")
        sys.exit(1)

    metadata_path = Path(args.metadata_file) if args.metadata_file else None
    if metadata_path and metadata_path.exists():
        metadata = json.loads(metadata_path.read_text(encoding="utf-8"))
    else:
        metadata = {
            "title": args.title or "Sleep Story",
            "description": "A soothing AI-generated sleep story.",
            "tags": "sleep story,bedtime,relaxation",
        }

    video_id = upload_to_youtube(config, video_path, metadata)
    if video_id:
        print(f"Uploaded: https://youtu.be/{video_id}")
    else:
        print("Upload failed. Check logs for details.")
        sys.exit(1)


def cmd_run_pipeline(args: argparse.Namespace) -> None:
    """CLI handler: run the full pipeline."""
    results = run_pipeline(
        topic=args.topic or "",
        duration_minutes=args.duration,
        style=args.style or "",
        orientation=args.orientation or "",
        enable_images=args.enable_images,
        enable_youtube=args.enable_youtube,
    )
    print("\n--- Pipeline Results ---")
    for key, value in results.items():
        print(f"  {key}: {value}")


def build_parser() -> argparse.ArgumentParser:
    """Build the CLI argument parser.

    Returns:
        Configured ArgumentParser.
    """
    parser = argparse.ArgumentParser(
        prog="sleep-story",
        description="Automated YouTube Sleep Story Generator",
    )
    subparsers = parser.add_subparsers(dest="command", help="Available commands")

    # generate-story
    p_story = subparsers.add_parser("generate-story", help="Generate story text")
    p_story.add_argument("--topic", type=str, default="", help="Story topic")
    p_story.add_argument("--duration", type=int, default=None, help="Duration in minutes")
    p_story.add_argument("--style", type=str, default="", help="Narrative style")
    p_story.set_defaults(func=cmd_generate_story)

    # generate-audio
    p_audio = subparsers.add_parser("generate-audio", help="Generate TTS audio")
    p_audio.add_argument("story_file", type=str, help="Path to the story text file")
    p_audio.set_defaults(func=cmd_generate_audio)

    # generate-images
    p_images = subparsers.add_parser("generate-images", help="Generate background images")
    p_images.add_argument("--topic", type=str, default="", help="Image theme topic")
    p_images.add_argument("--num-images", type=int, default=12, help="Number of images")
    p_images.set_defaults(func=cmd_generate_images)

    # build-video
    p_video = subparsers.add_parser("build-video", help="Assemble video from audio + images")
    p_video.add_argument("audio_file", type=str, help="Path to the master audio file")
    p_video.add_argument("image_dir", type=str, help="Directory containing background images")
    p_video.add_argument("--orientation", type=str, default="", help="landscape or portrait")
    p_video.set_defaults(func=cmd_build_video)

    # upload-youtube
    p_upload = subparsers.add_parser("upload-youtube", help="Upload video to YouTube")
    p_upload.add_argument("video_file", type=str, help="Path to the MP4 video file")
    p_upload.add_argument("--metadata-file", type=str, default=None, help="Path to metadata JSON")
    p_upload.add_argument("--title", type=str, default="", help="Video title (if no metadata file)")
    p_upload.set_defaults(func=cmd_upload_youtube)

    # run-pipeline
    p_pipe = subparsers.add_parser("run-pipeline", help="Run the full pipeline")
    p_pipe.add_argument("--topic", type=str, default="", help="Story topic")
    p_pipe.add_argument("--duration", type=int, default=None, help="Duration in minutes")
    p_pipe.add_argument("--style", type=str, default="", help="Narrative style")
    p_pipe.add_argument("--orientation", type=str, default="", help="landscape or portrait")
    p_pipe.add_argument("--enable-images", action="store_true", default=None, help="Enable image generation")
    p_pipe.add_argument("--no-images", dest="enable_images", action="store_false", help="Disable image generation")
    p_pipe.add_argument("--enable-youtube", action="store_true", default=None, help="Enable YouTube upload")
    p_pipe.add_argument("--no-youtube", dest="enable_youtube", action="store_false", help="Disable YouTube upload")
    p_pipe.set_defaults(func=cmd_run_pipeline)

    return parser


def main() -> None:
    """CLI entry point."""
    parser = build_parser()
    args = parser.parse_args()

    if not args.command:
        parser.print_help()
        sys.exit(1)

    args.func(args)


if __name__ == "__main__":
    main()

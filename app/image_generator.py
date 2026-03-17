"""Image generation module using Google Gemini image generation API.

Generates calm background images for the sleep story video.
Falls back to generated solid-color gradient images if API fails.
"""

import io
import logging
import re
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter

from google import genai
from google.genai import types

from app.config import Config
from app.prompts import image_prompts_prompt

logger = logging.getLogger("sleep_story")

# Fallback color palettes — soft, calming gradients
_FALLBACK_PALETTES: list[tuple[tuple[int, int, int], tuple[int, int, int]]] = [
    ((25, 25, 80), (60, 60, 120)),       # deep navy
    ((20, 40, 60), (40, 80, 100)),       # midnight blue
    ((30, 30, 50), (70, 50, 80)),        # dark purple
    ((15, 35, 55), (35, 70, 90)),        # ocean night
    ((25, 20, 45), (55, 40, 75)),        # violet dusk
    ((10, 30, 50), (30, 60, 80)),        # deep teal
    ((35, 25, 50), (65, 45, 80)),        # plum twilight
    ((20, 35, 45), (45, 65, 75)),        # slate blue
    ((15, 25, 40), (40, 55, 70)),        # storm grey blue
    ((25, 30, 55), (55, 60, 90)),        # periwinkle night
    ((20, 20, 35), (50, 45, 65)),        # charcoal lavender
    ((30, 35, 60), (60, 65, 95)),        # steel blue
    ((10, 20, 40), (35, 50, 70)),        # dark ocean
    ((25, 15, 40), (55, 35, 70)),        # dark magenta
    ((20, 30, 50), (50, 60, 80)),        # dusk blue
    ((15, 20, 45), (45, 50, 75)),        # indigo night
]


def generate_images(
    config: Config,
    topic: str,
    output_dir: Path,
    run_id: str,
    num_images: int = 12,
) -> list[Path]:
    """Generate background images for the video.

    Tries the Gemini image API first. If that fails, falls back to
    procedurally generated gradient images.

    Args:
        config: Application configuration.
        topic: The story topic (for image prompt context).
        output_dir: Directory to save images.
        run_id: Unique run identifier.
        num_images: Number of images to generate.

    Returns:
        List of paths to generated images.
    """
    output_dir.mkdir(parents=True, exist_ok=True)

    if not config.enable_image_generation:
        logger.info("Image generation disabled. Using fallback images.")
        return _generate_fallback_images(output_dir, run_id, num_images, config)

    try:
        prompts = _generate_image_prompts(config, topic, num_images)
        images = _generate_images_from_prompts(config, prompts, output_dir, run_id)
        if images:
            return images
    except Exception:
        logger.warning("Image generation failed. Using fallback images.", exc_info=True)

    return _generate_fallback_images(output_dir, run_id, num_images, config)


def _generate_image_prompts(config: Config, topic: str, num_images: int) -> list[str]:
    """Use Gemini to generate image prompts.

    Args:
        config: Application configuration.
        topic: The story topic.
        num_images: Number of prompts to generate.

    Returns:
        List of image prompt strings.
    """
    client = genai.Client(api_key=config.gemini_api_key)
    response = client.models.generate_content(
        model=config.gemini_text_model,
        contents=image_prompts_prompt(topic, num_images),
    )

    raw = response.text.strip()
    prompts: list[str] = []
    for line in raw.split("\n"):
        line = line.strip()
        if line:
            # Remove numbering like "1. " or "1) "
            cleaned = re.sub(r"^\d+[\.\)]\s*", "", line)
            if cleaned:
                prompts.append(cleaned)

    logger.info("Generated %d image prompts", len(prompts))
    return prompts[:num_images]


def _generate_images_from_prompts(
    config: Config,
    prompts: list[str],
    output_dir: Path,
    run_id: str,
) -> list[Path]:
    """Generate images from prompts using Gemini image generation.

    Args:
        config: Application configuration.
        prompts: List of image description prompts.
        output_dir: Directory to save images.
        run_id: Run identifier.

    Returns:
        List of paths to generated images.
    """
    client = genai.Client(api_key=config.gemini_api_key)
    image_paths: list[Path] = []

    for i, prompt in enumerate(prompts):
        logger.info("Generating image %d/%d...", i + 1, len(prompts))
        try:
            response = client.models.generate_content(
                model=config.gemini_image_model,
                contents=f"Generate a calm, dreamy, high-quality background image: {prompt}",
                config=types.GenerateContentConfig(
                    response_modalities=["IMAGE", "TEXT"],
                ),
            )

            for part in response.candidates[0].content.parts:
                if part.inline_data and part.inline_data.mime_type.startswith("image/"):
                    img_path = output_dir / f"{run_id}_bg_{i:03d}.png"
                    img = Image.open(io.BytesIO(part.inline_data.data))
                    img = img.resize((1920, 1080), Image.LANCZOS)
                    img.save(str(img_path), "PNG")
                    image_paths.append(img_path)
                    logger.info("Saved image: %s", img_path.name)
                    break

        except Exception:
            logger.warning("Failed to generate image %d", i + 1, exc_info=True)

    return image_paths


def _generate_fallback_images(
    output_dir: Path,
    run_id: str,
    num_images: int,
    config: Config,
) -> list[Path]:
    """Generate simple gradient fallback images.

    Args:
        output_dir: Directory to save images.
        run_id: Run identifier.
        num_images: Number of images to generate.
        config: Application configuration.

    Returns:
        List of paths to generated fallback images.
    """
    if config.default_orientation == "portrait":
        width, height = 1080, 1920
    else:
        width, height = 1920, 1080

    image_paths: list[Path] = []

    for i in range(num_images):
        palette = _FALLBACK_PALETTES[i % len(_FALLBACK_PALETTES)]
        img = _create_gradient_image(width, height, palette[0], palette[1])
        img_path = output_dir / f"{run_id}_bg_{i:03d}.png"
        img.save(str(img_path), "PNG")
        image_paths.append(img_path)

    logger.info("Generated %d fallback gradient images", num_images)
    return image_paths


def _create_gradient_image(
    width: int,
    height: int,
    color_top: tuple[int, int, int],
    color_bottom: tuple[int, int, int],
) -> Image.Image:
    """Create a vertical gradient image.

    Args:
        width: Image width in pixels.
        height: Image height in pixels.
        color_top: RGB color for the top of the gradient.
        color_bottom: RGB color for the bottom of the gradient.

    Returns:
        A PIL Image with the gradient.
    """
    img = Image.new("RGB", (width, height))
    draw = ImageDraw.Draw(img)

    for y in range(height):
        ratio = y / height
        r = int(color_top[0] + (color_bottom[0] - color_top[0]) * ratio)
        g = int(color_top[1] + (color_bottom[1] - color_top[1]) * ratio)
        b = int(color_top[2] + (color_bottom[2] - color_top[2]) * ratio)
        draw.line([(0, y), (width, y)], fill=(r, g, b))

    # Add subtle noise/blur for a softer look
    img = img.filter(ImageFilter.GaussianBlur(radius=2))

    return img

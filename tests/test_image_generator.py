"""Tests for the image generator module."""

import os
from pathlib import Path
from unittest.mock import patch

from app.config import Config
from app.image_generator import _create_gradient_image, _generate_fallback_images


class TestCreateGradientImage:
    """Tests for _create_gradient_image."""

    def test_creates_correct_size(self) -> None:
        img = _create_gradient_image(200, 100, (0, 0, 0), (255, 255, 255))
        assert img.size == (200, 100)

    def test_creates_rgb_image(self) -> None:
        img = _create_gradient_image(100, 100, (10, 20, 30), (40, 50, 60))
        assert img.mode == "RGB"


class TestGenerateFallbackImages:
    """Tests for _generate_fallback_images."""

    def test_generates_correct_count(self, tmp_path: Path) -> None:
        with patch.dict(os.environ, {}, clear=True):
            config = Config()
            images = _generate_fallback_images(tmp_path, "test_run", 4, config)
            assert len(images) == 4
            for img_path in images:
                assert img_path.exists()
                assert img_path.suffix == ".png"

    def test_landscape_dimensions(self, tmp_path: Path) -> None:
        with patch.dict(os.environ, {"DEFAULT_ORIENTATION": "landscape"}, clear=True):
            config = Config()
            images = _generate_fallback_images(tmp_path, "test_run", 1, config)
            from PIL import Image
            img = Image.open(images[0])
            assert img.size == (1920, 1080)

    def test_portrait_dimensions(self, tmp_path: Path) -> None:
        with patch.dict(os.environ, {"DEFAULT_ORIENTATION": "portrait"}, clear=True):
            config = Config()
            images = _generate_fallback_images(tmp_path, "test_run", 1, config)
            from PIL import Image
            img = Image.open(images[0])
            assert img.size == (1080, 1920)

from pathlib import Path

import cv2
import pytest

# Sample reward screens. Some are raw 16:9 captures of the whole game window,
# others are already cropped down to the reward strip by screencapture.
IMAGE_DIR = Path(__file__).resolve().parent / "test_images"

# Crop ratios mirroring screencapture, which trims a full-window capture down to
# the horizontal strip holding the reward names.
PADDING_LEFT_RATIO = 1 / 4
PADDING_RIGHT_RATIO = 1 / 4
PADDING_TOP_RATIO = 1 / 2.62
PADDING_BOTTOM_RATIO = 1 / 1.75


def _is_reward_strip(img) -> bool:
    """An already-cropped strip is a thin, very wide band."""
    h, w = img.shape[:2]
    return h < w / 8


@pytest.fixture
def reward_strip(tmp_path):
    """
    Resolve a sample image to a path holding just the reward strip, cropping
    full-window captures the same way screencapture does.
    """

    def _load(name: str) -> Path:
        source = IMAGE_DIR / name
        if not source.exists():
            pytest.skip(f"sample image {name} is not available")

        img = cv2.imread(str(source))
        assert img is not None, f"could not read {source}"

        if _is_reward_strip(img):
            return source

        h, w = img.shape[:2]
        cropped = img[
            int(h * PADDING_TOP_RATIO): h - int(h * PADDING_BOTTOM_RATIO),
            int(w * PADDING_LEFT_RATIO): w - int(w * PADDING_RIGHT_RATIO),
        ]
        destination = tmp_path / f"{source.stem}.png"
        cv2.imwrite(str(destination), cropped)
        return destination

    return _load

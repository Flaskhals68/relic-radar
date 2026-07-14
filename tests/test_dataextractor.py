import cv2
import numpy as np
import pytest

from model.dataextractor import DataExtractor
from model.namematcher import UNTRADABLE_REWARDS, resolve_item_name

# The reward names visible in each sample capture, in left-to-right order.
SAMPLES = {
    "screenshot.png": [
        "Hystrix Prime Barrel",
        "Fang Prime Blade",
        "Xaku Prime Neuroptics Blueprint",
        "Revenant Prime Systems Blueprint",
    ],
    "test_cropped.png": [
        "Hystrix Prime Barrel",
        "Fang Prime Blade",
        "Xaku Prime Neuroptics Blueprint",
        "Revenant Prime Systems Blueprint",
    ],
    "full_img.png": [
        "Hystrix Prime Barrel",
        "Fang Prime Blade",
        "Xaku Prime Neuroptics Blueprint",
        "Revenant Prime Systems Blueprint",
    ],
    "test_1440p.png": [
        "Hystrix Prime Barrel",
        "Fang Prime Blade",
        "Xaku Prime Neuroptics Blueprint",
        "Revenant Prime Systems Blueprint",
    ],
    "screenshot2.png": [
        "Corvas Prime Receiver",
        "Bronco Prime Receiver",
        "Atlas Prime Blueprint",
        "Braton Prime Stock",
    ],
    "Warframe0001.jpg": [
        "Protea Prime Neuroptics Blueprint",
        "Akbronco Prime Link",
        "Burston Prime Stock",
        "Mag Prime Systems Blueprint",
    ],
    "Warframe0002.jpg": [
        "Bronco Prime Blueprint",
        "Burston Prime Barrel",
        "Lex Prime Blueprint",
    ],
    # Bulk rewards are labelled "2 X Forma Blueprint" on screen.
    "3_rewards.png": [
        "Forma Blueprint",
        "Braton Prime Receiver",
        "Forma Blueprint",
    ],
}

# Stand-in for the item list the API returns. Includes the near-miss names that
# an OCR'd reward could plausibly be snapped onto by mistake. Forma is excluded
# on purpose -- it is untradable, so the real market list has no entry for it.
KNOWN_ITEMS = sorted(
    {
        name
        for names in SAMPLES.values()
        for name in names
        if name not in UNTRADABLE_REWARDS
    }
    | {
        "Akbronco Prime Blueprint",
        "Akbronco Prime Receiver",
        "Bronco Prime Barrel",
        "Braton Prime Blueprint",
        "Burston Prime Receiver",
        "Fang Prime Handle",
        "Lex Prime Barrel",
        "Mag Prime Chassis Blueprint",
        "Protea Prime Chassis Blueprint",
        "Xaku Prime Chassis Blueprint",
    }
)


def resolve(raw_name: str) -> str | None:
    """Resolve a reward name the way Model does: market list, then untradables."""
    return resolve_item_name(raw_name, KNOWN_ITEMS) or resolve_item_name(
        raw_name, UNTRADABLE_REWARDS
    )


@pytest.fixture(scope="module")
def extractor():
    return DataExtractor()


@pytest.mark.parametrize("image_name, expected", SAMPLES.items())
def test_extracts_reward_names(extractor, reward_strip, image_name, expected):
    """
    End to end: every reward name on the screen is read and resolves to the
    right item. OCR is allowed to be imperfect, but only within the tolerance
    the name matcher covers.
    """
    raw_names = extractor.extract_item_names(reward_strip(image_name))

    resolved = [resolve(name) for name in raw_names]

    assert resolved == expected, f"raw OCR output was {raw_names}"


@pytest.mark.parametrize("image_name, expected", SAMPLES.items())
def test_detects_reward_count(extractor, reward_strip, image_name, expected):
    """
    Rewards are not laid out in evenly spaced columns, so the number of names
    has to come from where the text actually sits.
    """
    names = extractor.extract_item_names(reward_strip(image_name))

    assert len(names) == len(expected)


def test_reward_names_are_not_truncated(extractor, reward_strip):
    """
    Regression: columns used to be cut into equal-width slices, which sliced
    straight through the text -- "Bronco Prime Blueprint" came back as
    "Bronco Prime Bluep" and a leading word could be lost entirely.
    """
    names = extractor.extract_item_names(reward_strip("Warframe0002.jpg"))

    assert names[0].startswith("Bronco")
    assert names[0].endswith("Blueprint")
    assert names[2].startswith("Lex")


def test_bulk_reward_count_prefix_is_stripped(extractor, reward_strip):
    """"2 X Forma Blueprint" on screen is the item "Forma Blueprint"."""
    names = extractor.extract_item_names(reward_strip("3_rewards.png"))

    assert not any(name[0].isdigit() for name in names)


def test_returns_nothing_without_reward_text(extractor, tmp_path):
    """A screen with no gold reward text (i.e. not the reward screen)."""
    blank = tmp_path / "blank.png"
    cv2.imwrite(str(blank), np.zeros((70, 1280, 3), dtype=np.uint8))

    assert extractor.extract_item_names(blank) == []


def test_missing_image_raises(extractor, tmp_path):
    with pytest.raises(FileNotFoundError):
        extractor.extract_item_names(tmp_path / "does_not_exist.png")

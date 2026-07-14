import pytest

from model.dataclasses import ItemI18N, ItemShort
from model.model import Model


def _item(name: str, slug: str) -> ItemShort:
    return ItemShort(
        id=slug,
        slug=slug,
        game_ref="",
        i18n={"en": ItemI18N(name=name, sub_icon=f"sub_icons/{slug}.png")},
    )


class StubApi:
    """The market list, minus Forma -- which is untradable and really is absent."""

    def get_items(self):
        return [
            _item("Lex Prime Blueprint", "lex_prime_blueprint"),
            _item("Bronco Prime Receiver", "bronco_prime_receiver"),
        ]


@pytest.fixture
def model(monkeypatch):
    monkeypatch.setattr("model.model.Api", StubApi)
    return Model()


@pytest.mark.parametrize(
    "ocr_output",
    [
        "Forma Blueprint",
        "2 X Forma Blueprint",
        # The debris the Forma icon leaves around the name.
        "a. Forma Blueprint",
        "2X Forma Blueprint [",
    ],
)
def test_forma_is_reported_as_an_untradable_reward(model, ocr_output):
    data = model.get_item_data(ocr_output)

    assert data.name == "Forma Blueprint"
    assert data.tradable is False
    assert data.sell_value == 0


@pytest.mark.parametrize("ocr_output", ["Forma Blueprint", "2 X Forma Blueprint"])
def test_forma_carries_the_bundled_image(model, ocr_output):
    """Forma has no market listing, so its artwork is shipped with the app."""
    data = model.get_item_data(ocr_output)

    assert data.image_bytes is not None
    assert data.image_bytes.startswith(b"\x89PNG")


def test_bundled_image_is_read_only_once(model):
    first = model.get_item_data("Forma Blueprint").image_bytes
    second = model.get_item_data("2 X Forma Blueprint").image_bytes

    assert first is second


def test_missing_bundled_image_does_not_break_the_scan(model, tmp_path):
    model.LOCAL_IMAGES = {"Forma Blueprint": tmp_path / "absent.png"}
    model._local_image_cache.clear()

    data = model.get_item_data("Forma Blueprint")

    assert data.name == "Forma Blueprint"
    assert data.image_bytes is None


def test_unmatched_name_is_cleaned_before_display(model):
    """A name we cannot resolve still should not show OCR debris on the card."""
    data = model.get_item_data("* Orokin Cell [")

    assert data.name == "Orokin Cell"
    assert data.tradable is True

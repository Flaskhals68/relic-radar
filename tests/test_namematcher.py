import pytest

from model.namematcher import UNTRADABLE_REWARDS, clean_ocr_name, resolve_item_name

# Stand-in for the warframe.market item list. Note there is deliberately no
# "Forma Blueprint" here: Forma cannot be traded, so the market carries no
# listing for it and it can never resolve to a real item.
KNOWN_ITEMS = [
    "Akbronco Prime Blueprint",
    "Akbronco Prime Link",
    "Bronco Prime Blueprint",
    "Bronco Prime Receiver",
    "Hystrix Prime Barrel",
    "Lex Prime Blueprint",
    "Xaku Prime Neuroptics Blueprint",
]


def test_exact_name_resolves_to_itself():
    assert resolve_item_name("Lex Prime Blueprint", KNOWN_ITEMS) == "Lex Prime Blueprint"


def test_match_is_case_insensitive():
    assert resolve_item_name("lex prime blueprint", KNOWN_ITEMS) == "Lex Prime Blueprint"


@pytest.mark.parametrize(
    "ocr_output, expected",
    [
        # The single-character slips OCR keeps making on the small reward text.
        ("Hystlx Prime Barrel", "Hystrix Prime Barrel"),
        ("Xaku Prime Neufoptics Blueprint", "Xaku Prime Neuroptics Blueprint"),
        ("_Hystrix Prime Barrel", "Hystrix Prime Barrel"),
        ("Lex Prlme Blueprint", "Lex Prime Blueprint"),
    ],
)
def test_near_misses_snap_to_the_real_item(ocr_output, expected):
    assert resolve_item_name(ocr_output, KNOWN_ITEMS) == expected


@pytest.mark.parametrize("ocr_output", ["Bronco Prime Blueprint", "Bronco Prime Receiver"])
def test_bronco_is_not_confused_with_akbronco(ocr_output):
    """
    Regression: a fuzzy pass over a list of part terms rewrote "Bronco" as
    "Akbronco", pricing a different weapon entirely.
    """
    assert resolve_item_name(ocr_output, KNOWN_ITEMS) == ocr_output


def test_unrelated_text_does_not_resolve():
    assert resolve_item_name("Orokin Cell", KNOWN_ITEMS) is None


def test_empty_name_does_not_resolve():
    assert resolve_item_name("", KNOWN_ITEMS) is None


def test_forma_never_resolves_to_a_market_item():
    """
    Forma is untradable, so it must not be forced onto some unrelated item that
    happens to look similar -- it has to come back unmatched.
    """
    assert resolve_item_name("Forma Blueprint", KNOWN_ITEMS) is None


@pytest.mark.parametrize(
    "ocr_output",
    [
        "Forma Blueprint",
        # The debris the Forma reward's icon leaves around the name.
        "a. Forma Blueprint",
        "Forma Blueprint [",
        "* Forma Blueprint",
        "2 X Forma Blueprint",
        "2X Forma Blueprint",
        "Form Blueprint",
    ],
)
def test_forma_is_recognized_as_an_untradable_reward(ocr_output):
    assert resolve_item_name(ocr_output, UNTRADABLE_REWARDS) == "Forma Blueprint"


class TestCleanOcrName:
    @pytest.mark.parametrize(
        "raw, expected",
        [
            ("Forma Blueprint", "Forma Blueprint"),
            # Punctuation cannot occur in an item name.
            ("Forma Blueprint [", "Forma Blueprint"),
            ("a. Forma Blueprint", "Forma Blueprint"),
            ("- op Akbronco Prime Link", "op Akbronco Prime Link"),
            # The bulk-reward count, however tesseract splits it.
            ("2 X Forma Blueprint", "Forma Blueprint"),
            ("2X Forma Blueprint", "Forma Blueprint"),
            # A name that is already clean is left alone.
            ("Lex Prime Blueprint", "Lex Prime Blueprint"),
        ],
    )
    def test_strips_debris(self, raw, expected):
        assert clean_ocr_name(raw) == expected

    def test_pure_noise_cleans_to_nothing(self):
        assert clean_ocr_name("* [ . -") == ""

import pytest

from model.namematcher import resolve_item_name

KNOWN_ITEMS = [
    "Akbronco Prime Blueprint",
    "Akbronco Prime Link",
    "Bronco Prime Blueprint",
    "Bronco Prime Receiver",
    "Forma Blueprint",
    "Hystrix Prime Barrel",
    "Lex Prime Blueprint",
    "Xaku Prime Neuroptics Blueprint",
]


def test_exact_name_resolves_to_itself():
    assert resolve_item_name("Lex Prime Blueprint", KNOWN_ITEMS) == "Lex Prime Blueprint"


def test_match_is_case_insensitive():
    assert resolve_item_name("forma blueprint", KNOWN_ITEMS) == "Forma Blueprint"


@pytest.mark.parametrize(
    "ocr_output, expected",
    [
        # The single-character slips OCR keeps making on the small reward text.
        ("Hystlx Prime Barrel", "Hystrix Prime Barrel"),
        ("Xaku Prime Neufoptics Blueprint", "Xaku Prime Neuroptics Blueprint"),
        ("_Hystrix Prime Barrel", "Hystrix Prime Barrel"),
        ("Lex Prlme Blueprint", "Lex Prime Blueprint"),
        ("Form Blueprint", "Forma Blueprint"),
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

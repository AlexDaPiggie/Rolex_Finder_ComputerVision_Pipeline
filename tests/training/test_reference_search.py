import pytest

from src.training.reference_search import shown_reference, title_color, title_reference


@pytest.mark.parametrize("title, expected", [
    ("Rolex Submariner 116610LV Green Dial", "116610LV"),
    ("Rolex Datejust M126334 Blue Dial 41mm", "126334"),
    ("Rolex Datejust with a blue dial", None),
])
def test_title_reference(title, expected):
    assert title_reference(title) == expected


def test_title_color():
    assert title_color("Rolex Daytona 116528 Men's Yellow Gold Blue Dial watch") == "blue"
    assert title_color("Rolex Daytona 116528 watch") is None


def test_shown_reference_adds_letters_only_when_they_are_certain():
    known = {"116500": {"116500LN"}, "116610": {"116610LN", "116610LV"}, "16610": {"16610", "16610LV"},
             "16613": {"16613LB", "16613LN"}}
    assert shown_reference("116500", None, known) == ("116500LN", True)
    assert shown_reference("116610LV", "green", known) == ("116610LV", True)
    assert shown_reference("116610", "black", known) == ("116610", False)
    assert shown_reference("16610", "black", known) == ("16610", True)
    assert shown_reference("16613", "blue", known) == ("16613LB", True)
    assert shown_reference("16613", "champagne", known) == ("16613", False)
    assert shown_reference("1601", None, known) == ("1601", True)

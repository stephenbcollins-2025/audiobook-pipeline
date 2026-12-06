import json

import pytest

from audiobook.normalize import load_lexicon, normalize


@pytest.mark.parametrize("written, spoken", [
    ("$500", "500 dollars"),
    ("$1", "1 dollar"),
    ("$1,250", "1,250 dollars"),
    ("$2.50 per point", "2 dollars and 50 cents per point"),
    ("$4.00", "4 dollars"),
    ("-$375", "minus 375 dollars"),
    ("risk 0.5%", "risk 0.5 percent"),
    ("10:00 ET", "10 o'clock Eastern"),
    ("10:30 AM CT", "10 30 A M Central"),
    ("9:05 p.m.", "9 oh 5 P M"),
    ("10:00 AM", "10 A M"),
    ("10–11", "10 to 11"),
    ("sweep → displacement", "sweep, then displacement"),
    ("e.g. a stop", "for example a stop"),
    ("2 × 3", "2 times 3"),
])
def test_rules(written, spoken):
    assert normalize(written) == spoken


def test_lexicon_whole_words_only():
    lexicon = {"SOC": "sock", "MNQ": "M N Q"}
    assert normalize("SOC analyst trades MNQ", lexicon) == "sock analyst trades M N Q"
    assert normalize("SOCIAL and MNQZ", lexicon) == "SOCIAL and MNQZ"


def test_lexicon_longest_term_wins():
    lexicon = {"API": "A P I", "API Top 10": "A P I Top Ten"}
    assert normalize("OWASP API Top 10", lexicon) == "OWASP A P I Top Ten"


def test_load_lexicon_rejects_bad_shape(tmp_path):
    bad = tmp_path / "bad.json"
    bad.write_text(json.dumps({"MNQ": 1}))
    with pytest.raises(ValueError):
        load_lexicon(bad)


def test_example_lexicon_loads():
    assert load_lexicon("examples/lexicon.json")["VWAP"]

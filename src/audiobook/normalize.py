"""Turn written text into text a speech model reads correctly.

Text-to-speech models read what they see. "$2.50" may come out as
"dollar two point five zero" and "10:30 ET" as "ten thirty E T". Each rule
below rewrites one written pattern into the words a narrator would say.
Rules run in a fixed order, and every rule has a test in tests/test_normalize.py.
"""

from __future__ import annotations

import json
import re
from pathlib import Path

# Abbreviations that always read the same way. A lexicon file can add more.
ABBREVIATIONS = {
    "e.g.": "for example",
    "i.e.": "that is",
    "etc.": "and so on",
    "vs.": "versus",
    "approx.": "approximately",
    "min.": "minutes",
    "max.": "maximum",
}

TIME_ZONES = {
    "ET": "Eastern",
    "CT": "Central",
    "MT": "Mountain",
    "PT": "Pacific",
    "UTC": "U T C",
}

SYMBOLS = {
    "→": ", then ",
    "×": " times ",
    "≥": " at least ",
    "≤": " at most ",
    "≈": " about ",
    "&": " and ",
}

_DOLLARS = re.compile(r"(-|−)?\$(\d[\d,]*)(?:\.(\d{2}))?\b")
_PERCENT = re.compile(r"(\d)\s?%")
_TIME = re.compile(r"\b(\d{1,2}):(\d{2})(?:\s?([AaPp])\.?[Mm]\.?)?(?:\s(ET|CT|MT|PT|UTC)\b)?")
_RANGE = re.compile(r"(\d)\s?[–—-]\s?(\d)")
_SPACES = re.compile(r"\s+")


def load_lexicon(path: str | Path | None) -> dict[str, str]:
    """Read a JSON object of {"written": "spoken"} pairs, such as {"MNQ": "M N Q"}."""
    if path is None:
        return {}
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    if not isinstance(data, dict) or not all(
        isinstance(k, str) and isinstance(v, str) for k, v in data.items()
    ):
        raise ValueError(f"{path}: lexicon must be a JSON object of string pairs")
    return data


def _dollars(match: re.Match) -> str:
    sign, whole, cents = match.groups()
    words = f"{whole} dollars"
    if whole.replace(",", "") == "1":
        words = "1 dollar"
    if cents and cents != "00":
        words += f" and {int(cents)} cents"
    return ("minus " if sign else "") + words


def _time(match: re.Match) -> str:
    hour, minute, ampm, zone = match.groups()
    if minute == "00":
        spoken = f"{int(hour)} o'clock" if not ampm else f"{int(hour)}"
    elif minute.startswith("0"):
        spoken = f"{int(hour)} oh {int(minute)}"
    else:
        spoken = f"{int(hour)} {minute}"
    if ampm:
        spoken += " A M" if ampm.lower() == "a" else " P M"
    if zone:
        spoken += f" {TIME_ZONES[zone]}"
    return spoken


def _whole_word(term: str) -> re.Pattern:
    # Match the term only as a whole word, so "SOC" does not change "SOCIAL".
    return re.compile(r"(?<![\w$])" + re.escape(term) + r"(?![\w])")


def normalize(text: str, lexicon: dict[str, str] | None = None) -> str:
    """Rewrite one paragraph of text for narration."""
    for written, spoken in ABBREVIATIONS.items():
        text = text.replace(written, spoken)
    text = _DOLLARS.sub(_dollars, text)
    text = _PERCENT.sub(r"\1 percent", text)
    text = _TIME.sub(_time, text)
    text = _RANGE.sub(r"\1 to \2", text)
    for symbol, spoken in SYMBOLS.items():
        text = text.replace(symbol, spoken)
    # Longest terms first, so "MNQ futures" wins over "MNQ".
    for written in sorted(lexicon or {}, key=len, reverse=True):
        text = _whole_word(written).sub(lexicon[written], text)
    text = _SPACES.sub(" ", text).strip()
    return text.replace(" ,", ",")

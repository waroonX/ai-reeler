"""Clean narration text so TTS pronounces it naturally. (ASCII-only source on purpose.)"""
import re

from num2words import num2words

REPLACE = {
    "’": "'", "‘": "'", "“": '"', "”": '"',
    "—": ", ", "–": ", ", "…": "...",
    "&": " and ", "%": " percent", "vs.": "versus", "e.g.": "for example", "etc.": "and so on",
}


def _num(m: re.Match) -> str:
    s = m.group(0).replace(",", "")
    try:
        if s.endswith(("st", "nd", "rd", "th")):
            return num2words(int(s[:-2]), to="ordinal")
        if "." in s:
            return num2words(float(s))
        n = int(s)
        if 1100 <= n <= 2099:  # likely a year
            return num2words(n, to="year")
        return num2words(n)
    except ValueError:
        return s


def _money(m: re.Match) -> str:
    v = float(m.group(1).replace(",", ""))
    return num2words(v, to="currency", currency="USD").replace(", zero cents", "")


def normalize(text: str) -> str:
    for a, b in REPLACE.items():
        text = text.replace(a, b)
    text = re.sub(r"\$(\d[\d,]*(?:\.\d+)?)", _money, text)
    text = re.sub(r"\b(\d+)x\b", r"\1 times", text)
    text = re.sub(r"\b\d[\d,]*(?:\.\d+)?(?:st|nd|rd|th)?\b", _num, text)
    text = re.sub(r"!+", "!", text)
    text = re.sub(r"\s+", " ", text)
    text = re.sub(r"\s+([,.!?])", r"\1", text)
    text = re.sub(r",\s*([,.!?])", r"\1", text)
    return text.strip()

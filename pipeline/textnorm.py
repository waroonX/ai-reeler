"""Clean narration text so TTS pronounces it naturally. (ASCII-only source on purpose.)"""
import re

from num2words import num2words

REPLACE = {
    "’": "'", "‘": "'", "“": '"', "”": '"',
    "—": ", ", "–": ", ", "…": "...",
    "&": " and ", "%": " percent", "vs.": "versus", "e.g.": "for example", "etc.": "and so on",
}

# Words the TTS gets wrong. Matched as whole words, case-sensitive first, then case-insensitive.
PRONOUNCE = {
    # Plain AI, LLM, GPU, CPU, API, GPT, TPU, NLP, ML are already spoken smoothly by the TTS (espeak spells them
    # with natural stress). Spaced letters are WORSE: "A I" -> "uh eye", "A.I." -> pauses. Only fix what it gets wrong.
    "MoE": "M O E", "MoEs": "M O Es",
    "AIs": "AIs", "LLMs": "L L Ms", "GPUs": "G P Us", "CPUs": "C P Us", "APIs": "ay P Is",
    "LoRA": "LoRA", "RAG": "rag", "VRAM": "V ram", "RAM": "ram", "SQL": "sequel", "GUI": "gooey",
    "CUDA": "kooda", "FFN": "F F N",
    # Python ecosystem (web-checked 2026-12-18): NumPy "num-pie", SciPy "sigh-pie", scikit-learn "sigh-kit learn"
    # (scikit-learn FAQ), Jupyter said like the planet Jupiter (core developers). Without these the caps rule below
    # spells NumPy/SciPy letter by letter.
    "NumPy": "num pie", "SciPy": "sigh pie", "scikit-learn": "sigh kit learn", "Jupyter": "Jupiter",
    "PyTorch": "pie torch", "Keras": "kerris", "MATLAB": "mat lab", "Matplotlib": "mat plot lib",
}
# all-caps words the TTS already reads well (or real words / names): never spelled out letter by letter
NOT_ACRONYMS = {"NASA", "NATO", "OK", "UNESCO", "LEGO", "WIRED", "IKEA",
                "AI", "AIs", "LLM", "GPU", "CPU", "API", "GPT", "TPU", "NLP", "ML", "RAG", "RAM", "LoRA"}


def _spell(m: re.Match) -> str:
    w = m.group(0)
    if w in NOT_ACRONYMS:
        return w
    caps = sum(1 for c in w if c.isupper())
    if len(w) <= 5 and caps >= 2:
        return " ".join("ay" if c == "A" else c for c in w.upper())
    return w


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


def _size_pair(m: re.Match) -> str:  # 8x7B -> "eight by seven B"
    return f"{num2words(int(m.group(1)))} by {num2words(int(m.group(2)))} {m.group(3).upper()}"


def _size(m: re.Match) -> str:  # 70B / 1.5T -> "seventy B"
    n = float(m.group(1))
    return f"{num2words(int(n) if n == int(n) else n)} {m.group(2).upper()}"


def normalize(text: str, extra: dict | None = None) -> str:
    """extra = per-script overrides {"word": "say it like this"} applied first."""
    for a, b in REPLACE.items():
        text = text.replace(a, b)
    for k, v in {**PRONOUNCE, **(extra or {})}.items():
        text = re.sub(rf"(?<![A-Za-z0-9]){re.escape(k)}(?![A-Za-z0-9])", v, text)
    text = re.sub(r"\b(\d+)x(\d+)([BMTbmt])\b", _size_pair, text)
    text = re.sub(r"\b(\d+(?:\.\d+)?)([BMTbmt])\b", _size, text)
    text = re.sub(r"\$(\d[\d,]*(?:\.\d+)?)", _money, text)
    text = re.sub(r"\b(\d+)x\b", r"\1 times", text)
    text = re.sub(r"\b\d[\d,]*(?:\.\d+)?(?:st|nd|rd|th)?\b", _num, text)
    text = re.sub(r"\b[A-Za-z]{2,5}\b", _spell, text)
    text = re.sub(r"!+", "!", text)
    text = re.sub(r"\s+", " ", text)
    text = re.sub(r"\s+([,.!?])", r"\1", text)
    text = re.sub(r",\s*([,.!?])", r"\1", text)
    return text.strip()

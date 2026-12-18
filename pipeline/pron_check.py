"""Pronunciation safety net for reels (ASCII-only source on purpose).

Two checks, both run by make_reel.py every time audio is rendered:
  1. BEFORE rendering: list tech terms / names in the narration that are not in the verified glossary
     (textnorm.PRONOUNCE). These must be looked up (web search / project docs) and added to the glossary or to the
     script's "pronounce" overrides before the voice is rendered.
  2. AFTER whisper transcribes the render: for every glossary term in the narration, check that whisper heard the
     intended spoken form (not letter by letter, not a different word). Mismatches are printed and saved to
     pronunciation_check.txt so they are caught before the reel is sent.
"""
import re
from difflib import SequenceMatcher

from textnorm import PRONOUNCE, normalize

# plain words / names the TTS is known to say correctly; extend when a term has been heard and confirmed
SAFE = {"Python", "Guido", "Van", "Rossum", "MATLAB", "Matplotlib", "TensorFlow", "Kaggle", "Hugging", "Face", "Google",
        "Facebook", "Daily", "Dose", "Fortran", "C", "GPU", "AI", "GPUs", "CPU", "LLM", "API", "RAM", "RAG", "MCP",
        "Part", "Step", "Follow"}


def _terms(text: str):
    """Tokens that carry pronunciation risk: camel/mixed case, all caps, hyphenated, or containing digits plus letters."""
    for tok in re.findall(r"[A-Za-z][A-Za-z0-9+#-]*", text):
        mixed = any(c.isupper() for c in tok[1:]) and any(c.islower() for c in tok)
        caps = len(tok) >= 2 and tok.isupper()
        if mixed or caps or "-" in tok or any(c.isdigit() for c in tok) or "+" in tok or "#" in tok:
            yield tok


def unverified(script: dict, pron: dict | None = None) -> list[str]:
    known = set(PRONOUNCE) | set(pron or {}) | SAFE
    seen = []
    for sc in script["scenes"]:
        for t in _terms(sc["narration"]):
            if t not in known and t not in seen:
                seen.append(t)
    return seen


def _letters(s: str) -> str:
    return re.sub(r"[^a-z]", "", s.lower())


def check_heard(script: dict, raw: list[dict], pron: dict | None = None) -> list[str]:
    """Compare what whisper heard with how each glossary term was meant to be said. Returns problem lines."""
    heard = _letters("".join(t["text"] for t in raw))
    toks = [t["text"].strip() for t in raw]
    problems = []
    narr = " ".join(sc["narration"] for sc in script["scenes"])
    table = {**PRONOUNCE, **(pron or {})}
    for term, say in table.items():
        n = len(re.findall(rf"(?<![A-Za-z0-9]){re.escape(term)}(?![A-Za-z0-9])", narr))
        if not n:
            continue
        want = _letters(say)
        if not want:
            continue
        # whisper usually writes a word with its normal spelling when it heard it right ("Num Py"), so a match to
        # either the respelling or the real spelling counts; a letter-by-letter reading matches neither.
        best = 0.0
        for target in (want, _letters(term)):
            w = len(target)
            for i in range(0, max(1, len(heard) - w + 1)):
                best = max(best, SequenceMatcher(None, target, heard[i:i + w + 2], autojunk=False).ratio())
        if best < 0.8:
            problems.append(f"'{term}' meant as '{say}' - whisper heard something different (match {best:.2f}); "
                            f"adjust the respelling in textnorm.PRONOUNCE or the script's \"pronounce\" and re-render")
    # any run of 3+ single capital letters that is not a deliberate acronym is probably a word spelled out
    run, start = 0, 0
    for i, t in enumerate(toks + [""]):
        if len(t) == 1 and t.isalpha() and t.isupper():
            if run == 0:
                start = i
            run += 1
        else:
            if run >= 4:
                problems.append("letter-by-letter reading near: " + " ".join(toks[max(0, start - 1):i + 1]))
            run = 0
    return problems


def report(out, script, raw, pron=None):
    probs = check_heard(script, raw, pron)
    lines = ["PRONUNCIATION CHECK (whisper heard vs intended)"] + (probs or ["ok - every glossary term was heard as intended"])
    text = "\n".join(lines)
    (out / "pronunciation_check.txt").write_text(text + "\n", encoding="utf-8")
    print("  " + text.replace("\n", "\n  "), flush=True)
    return probs


def preflight(script, pron=None):
    """Print terms that still need a web lookup before the voice is rendered."""
    todo = unverified(script, pron)
    if todo:
        print("  PRONUNCIATION PRE-CHECK: look these up (web) and add a respelling if the TTS may say them wrong: "
              + ", ".join(todo), flush=True)
    else:
        print("  pronunciation pre-check: all risky terms are in the verified glossary", flush=True)
    for t in sorted({x for sc in script["scenes"] for x in _terms(sc["narration"])}):
        if t in PRONOUNCE or t in (pron or {}):
            print(f"    {t} -> {normalize(t, pron)}", flush=True)
    return todo

"""Make captions show the SCRIPT's words (e.g. "MoE"), timed by what whisper heard.

Whisper only provides timing; its spelling is often wrong for jargon ("Use MoE" -> "you smoke E").
For each scene we align the letters of the spoken text against the letters whisper heard
(difflib), give every script word the time of its first matched letter, and interpolate
the letters that did not match.
"""
import re
from difflib import SequenceMatcher

from textnorm import normalize


def _letters(s: str) -> str:
    return re.sub(r"[^a-z0-9]", "", s.lower())


def align_captions(whisper: list[dict], scenes: list[dict], extra: dict | None = None, pad_ms: int = 150) -> list[dict]:
    """whisper: tokens [{text,startMs,endMs}]. scenes: [{start, dur, narration}] (seconds).
    Returns one caption token per script word: {text, startMs, endMs, timestampMs, confidence}."""
    # whisper letters with per-letter times
    wch, wt = [], []
    for t in whisper:
        L = _letters(t["text"])
        if not L:
            continue
        span = max(1, t["endMs"] - t["startMs"])
        for k, c in enumerate(L):
            wch.append(c)
            wt.append((t["startMs"] + span * k / len(L), t["startMs"] + span * (k + 1) / len(L)))
    out: list[dict] = []
    for si, sc in enumerate(scenes):
        lo = int(sc["start"] * 1000) - pad_ms
        hi = int((sc["start"] + sc["dur"]) * 1000) - pad_ms if si == len(scenes) - 1 else int(scenes[si + 1]["start"] * 1000) - pad_ms
        idx = [i for i, (a, b) in enumerate(wt) if lo <= (a + b) / 2 < hi]
        words = sc["narration"].split()
        if not words:
            continue
        # spoken letters per script word
        spoken, owner = "", []
        for wi, w in enumerate(words):
            L = _letters(normalize(w, extra))
            spoken += L
            owner += [wi] * len(L)
        w_letters = "".join(wch[i] for i in idx)
        w_times = [wt[i] for i in idx]
        t_start = [None] * len(spoken)
        if spoken and w_letters:
            for a, b, n in SequenceMatcher(None, spoken, w_letters, autojunk=False).get_matching_blocks():
                for k in range(n):
                    t_start[a + k] = w_times[b + k][0]
        # fill gaps by interpolation between known letters (bounded by the scene's own whisper span)
        first = w_times[0][0] if w_times else sc["start"] * 1000
        last = w_times[-1][1] if w_times else (sc["start"] + sc["dur"]) * 1000
        known = [(i, t) for i, t in enumerate(t_start) if t is not None]
        pts = [(-1, first)] + known + [(len(spoken), last)]
        for (i0, t0), (i1, t1) in zip(pts, pts[1:]):
            for i in range(i0 + 1, i1):
                if t_start[i] is None:
                    t_start[i] = t0 + (t1 - t0) * (i - i0) / (i1 - i0)
        # one token per script word
        starts = []
        for wi in range(len(words)):
            pos = [i for i, o in enumerate(owner) if o == wi]
            starts.append(t_start[pos[0]] if pos else None)
        for wi, s in enumerate(starts):  # words with no letters (e.g. "-") inherit neighbours
            if s is None:
                starts[wi] = starts[wi - 1] if wi else first
        for wi, w in enumerate(words):
            s = starts[wi]
            e = starts[wi + 1] if wi + 1 < len(words) else last
            if e <= s:
                e = s + 120
            out.append({"text": " " + w, "startMs": int(s), "endMs": int(e), "timestampMs": int((s + e) / 2), "confidence": 1.0})
    # monotonic times
    for a, b in zip(out, out[1:]):
        if b["startMs"] < a["startMs"]:
            b["startMs"] = a["startMs"]
        if a["endMs"] > b["startMs"]:
            a["endMs"] = max(a["startMs"] + 60, b["startMs"])
    return out

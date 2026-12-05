"""Topic -> scene plan JSON using a local Ollama model."""
import json
import requests

OLLAMA = "http://localhost:11434/api/generate"
MODEL = "qwen2.5:3b"

PROMPT = """You write viral vertical short-video scripts (YouTube Shorts / Reels).
Topic: {topic}

Return ONLY JSON with this shape:
{{
  "title": "short catchy title",
  "scenes": [
    {{
      "narration": "1-2 spoken sentences for this scene",
      "on_screen_text": "2-5 word punchy headline",
      "image_prompt": "vivid description of a 2D illustration for this scene, flat vector art style, no text"
    }}
  ]
}}

Rules:
- Exactly {n_scenes} scenes.
- Each scene narration must be between {lo} and {hi} words (about {words} words in total). Short punchy sentences.
- Scene 1 must be a strong hook; the last scene a short call to action or punchline.
- Simple spoken English, no emojis, no hashtags, no stage directions.
{guidance}"""


def _once(topic, words, n_scenes, guidance=""):
    per = words // n_scenes
    r = requests.post(
        OLLAMA,
        json={
            "model": MODEL,
            "prompt": PROMPT.format(topic=topic, n_scenes=n_scenes, words=words, lo=per - 3, hi=per + 3,
                                    guidance=guidance),
            "format": "json",
            "stream": False,
            "options": {"temperature": 0.8},
        },
        timeout=600,
    )
    r.raise_for_status()
    data = json.loads(r.json()["response"])
    scenes = [s for s in data.get("scenes", []) if s.get("narration")]
    if not scenes:
        raise ValueError("LLM returned no scenes")
    for s in scenes:
        s.setdefault("on_screen_text", "")
        s.setdefault("image_prompt", topic)
    out = {"title": data.get("title", topic), "scenes": scenes}
    if data.get("mood") in ("sad", "warm", "calm"):
        out["mood"] = data["mood"]
    for k in ("thumbnail_title", "thumbnail_highlight", "thumbnail_kicker", "thumbnail_subtitle", "thumbnail_scene", "thumbnail_focus"):
        if data.get(k) not in (None, ""):
            out[k] = data[k]
    return out


def _words(script):
    return sum(len(s["narration"].split()) for s in script["scenes"])


def generate_script(topic: str, seconds: int = 25, n_scenes: int = 5, tries: int = 5,
                    guidance: str = "", wps: float = 2.4) -> dict:
    """Small local models miss word counts, so retry and keep the closest to target."""
    words = int(seconds * wps)  # Kokoro speaks ~2.9 w/s; 2.4 leaves room for gaps
    best = None
    for n in range(tries):
        try:
            s = _once(topic, words, n_scenes, guidance)
        except (ValueError, json.JSONDecodeError):
            continue
        w = _words(s)
        print(f"  script try {n + 1}: {w} words (target ~{words})")
        if best is None or abs(w - words) < abs(_words(best) - words):
            best = s
        if 0.85 * words <= w <= 1.2 * words:
            break
    if best is None:
        raise RuntimeError("LLM produced no usable script")
    return best


if __name__ == "__main__":
    import sys

    print(json.dumps(generate_script(sys.argv[1]), indent=2))

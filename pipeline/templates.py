"""Reel templates: a saved look + pacing + script style, learned from reference videos.

Templates live OUTSIDE the git repo (reference videos are usually other people's content):
  E:/Ai Reels/templates/<name>/
      template.json            the template (edit this)
      references/<video>       copies of the reference videos
      analysis/<video-stem>/   analysis.json, contact.jpg, frames/ per reference
      preview.png              still rendered with this template's style

Usage (uv run python pipeline/templates.py ...):
  list                         list templates
  show <name>                  print template.json
  new <name>                   create a template with default values
  add-ref <name> <video>...    copy reference video(s) in and analyze them
  validate <name>              check template.json for mistakes
  preview <name>               render preview.png with the template's style
"""
import json
import shutil
import subprocess
import sys
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TEMPLATES = ROOT.parent / "templates"
VOICES = ROOT.parent / "voices"
FONTS = ["Impact", "Anton", "Bangers", "Bebas Neue", "Inter", "Montserrat", "Oswald", "Poppins",
         "Playfair Display", "Cormorant Garamond", "Lora", "EB Garamond"]
MUSIC_MOODS = ["reflective", "peaceful", "hopeful"]
KOKORO_VOICES = ["af_heart", "af_bella", "af_nicole", "af_sky", "am_michael", "am_fenrir", "am_puck",
                 "bm_george", "bm_lewis", "bf_emma", "bf_isabella"]

DEFAULT = {
    "name": "",
    "description": "What this template is for and what it looks like.",
    "created": "",
    "references": [],
    # seconds: 15-59 allowed. lead_in/tail: seconds of picture+music before the first / after the last word.
    # text_from: which script field is shown on screen per scene ("on_screen_text" headline or full "narration").
    "video": {"seconds": 25, "scenes": 5, "lead_in": 0.0, "tail": 0.4, "text_from": "on_screen_text"},
    "script": {
        "tone": "energetic, curious, conversational",
        "words_per_second": 2.4,
        "structure": ["hook: surprising question or claim", "fact", "fact", "fact", "punchline or call to action"],
        "notes": "",
        "hook_examples": [],
    },
    "voice": {"engine": "kokoro", "voice": "af_heart", "speed": 1.0, "pause": 0.22},
    # background music from E:/Ai Reels/music (catalog.json). file: optional "mood/name.mp3" or track title.
    "music": {"enabled": False, "mood": "peaceful", "file": None, "volume": 0.22, "start": 0, "fade_in": 1.5,
              "fade_out": 2.5, "duck": True},
    "images": {"enabled": True, "provider": "pollinations",
               "style": "flat vector illustration, bold colors, clean shapes, vertical composition, no text, no watermark"},
    "style": {
        "captions": {"enabled": True, "font": "Impact", "fontSize": 72, "color": "#ffffff", "highlightColor": "#facc15",
                     "highlightBg": None, "strokeColor": "#000000", "strokeWidth": 3, "top": 1180,
                     "wordsPerGroup": 3, "uppercase": True},
        "headline": {"enabled": True, "font": "Impact", "fontSize": 112, "color": "#ffffff", "top": 200,
                     "uppercase": True, "animation": "pop", "bg": None},
        "motion": {"zoom": 0.2, "pan": 30, "transition": "fade"},
        "overlay": {"top": 0.45, "bottom": 0.55},
        "mascot": {"enabled": True, "color": "#fbbf24", "position": "right"},
        "progressBar": {"enabled": False, "color": "#facc15"},
        "background": [["#1e1b4b", "#7c3aed"], ["#0c4a6e", "#06b6d4"], ["#7c2d12", "#f59e0b"]],
    },
}


def path(name: str) -> Path:
    return TEMPLATES / name / "template.json"


def load(name: str) -> dict:
    p = path(name)
    if not p.exists():
        avail = ", ".join(sorted(d.name for d in TEMPLATES.glob("*") if (d / "template.json").exists())) or "none"
        sys.exit(f"Template '{name}' not found ({p}). Available: {avail}")
    t = json.loads(p.read_text(encoding="utf-8"))
    return _deep_merge(json.loads(json.dumps(DEFAULT)), t)


def _deep_merge(base: dict, over: dict) -> dict:
    for k, v in over.items():
        base[k] = _deep_merge(base[k], v) if isinstance(v, dict) and isinstance(base.get(k), dict) else v
    return base


def save(name: str, t: dict):
    path(name).parent.mkdir(parents=True, exist_ok=True)
    path(name).write_text(json.dumps(t, indent=2), encoding="utf-8")


def new(name: str):
    if path(name).exists():
        sys.exit(f"Template '{name}' already exists: {path(name)}")
    t = json.loads(json.dumps(DEFAULT))
    t["name"], t["created"] = name, date.today().isoformat()
    save(name, t)
    print(f"created {path(name)}")


def add_ref(name: str, videos: list[str]):
    sys.path.insert(0, str(Path(__file__).parent))
    from analyze_ref import analyze

    if not path(name).exists():
        new(name)
    t = json.loads(path(name).read_text(encoding="utf-8"))
    d = TEMPLATES / name
    for v in videos:
        src = Path(v).expanduser().resolve()
        if not src.exists():
            print(f"  missing: {src}")
            continue
        dst = d / "references" / src.name
        dst.parent.mkdir(parents=True, exist_ok=True)
        if src != dst:
            shutil.copy2(src, dst)
        a = analyze(dst, d / "analysis" / dst.stem)
        if dst.name not in t["references"]:
            t["references"].append(dst.name)
        s = a.get("speech") or {}
        print(json.dumps({
            "reference": dst.name, "duration": a["duration"], "aspect": a["aspect"], "shots": a["shot_count"],
            "avg_shot_seconds": a["avg_shot_seconds"], "words_per_second": s.get("words_per_second"),
            "speech_coverage": s.get("speech_coverage"), "hook_first_3s": s.get("hook_first_3s"),
            "palette": a["palette"],
            "contact_sheet": str(d / "analysis" / dst.stem / "contact.jpg"),
            "frames_dir": str(d / "analysis" / dst.stem / "frames"),
            "analysis": str(d / "analysis" / dst.stem / "analysis.json"),
        }, indent=2))
    save(name, t)


def validate(name: str) -> list[str]:
    t = load(name)
    errs = []
    st = t["style"]
    for part in ("captions", "headline"):
        f = st[part].get("font")
        if f not in FONTS:
            errs.append(f"style.{part}.font '{f}' unknown; use one of {FONTS}")
    if st.get("watermark", {}).get("font", "Lora") not in FONTS:
        errs.append(f"style.watermark.font unknown; use one of {FONTS}")
    if st["headline"]["animation"] not in ("pop", "slide", "fade", "reveal"):
        errs.append("style.headline.animation must be pop|slide|fade|reveal")
    if st["motion"]["transition"] not in ("fade", "cut", "flash", "crossfade"):
        errs.append("style.motion.transition must be fade|cut|flash|crossfade")
    mu = t["music"]
    if mu["enabled"] and mu["mood"] not in MUSIC_MOODS and not mu.get("file"):
        errs.append(f"music.mood must be one of {MUSIC_MOODS} (or set music.file)")
    if not 0 <= float(mu["volume"]) <= 1:
        errs.append("music.volume should be 0-1 (0.15-0.3 sits nicely under a voice)")
    if t["video"]["text_from"] not in ("on_screen_text", "narration"):
        errs.append("video.text_from must be on_screen_text|narration")
    if not 0 <= st["captions"]["top"] <= 1800:
        errs.append("style.captions.top must be 0-1800 (frame is 1920 tall)")
    v = t["voice"]
    if v["engine"] == "kokoro" and v["voice"] not in KOKORO_VOICES:
        errs.append(f"voice.voice '{v['voice']}' not a known Kokoro voice: {KOKORO_VOICES}")
    if v["engine"] == "clone" and not (VOICES / f"{v.get('name', '')}.wav").exists():
        errs.append(f"voice.name '{v.get('name')}' has no recording in {VOICES}")
    if not 15 <= t["video"]["seconds"] <= 59:
        errs.append("video.seconds must be 15-59 (Shorts limit is under 60)")
    if not 2 <= t["video"]["scenes"] <= 12:
        errs.append("video.scenes should be 2-12")
    if not 1.5 <= t["script"]["words_per_second"] <= 3.5:
        errs.append("script.words_per_second should be 1.5-3.5")
    print("OK" if not errs else "\n".join("ERROR: " + e for e in errs))
    return errs


def preview(name: str):
    """Render one still (frame ~2s) using placeholder content and this template's style."""
    t = load(name)
    d = TEMPLATES / name
    words = "this is how your captions will look in every reel".split()
    caps, ms = [], 0
    for w in words:
        caps.append({"text": " " + w, "startMs": ms, "endMs": ms + 320})
        ms += 340
    props = {
        "title": "preview", "totalFrames": 120, "audio": "",
        "scenes": [{"startFrame": 0, "durationFrames": 120, "text": "Sample headline here", "image": None}],
        "captions": caps, "style": t["style"],
    }
    pj = d / "_preview_props.json"
    pj.write_text(json.dumps(props), encoding="utf-8")
    out = d / "preview.png"
    subprocess.run(["npx", "remotion", "still", "src/index.ts", "Reel", str(out), "--frame=60", f"--props={pj}",
                    "--scale=0.5", "--log=error"], cwd=ROOT / "remotion", check=True, shell=sys.platform == "win32")
    pj.unlink(missing_ok=True)
    print(f"preview: {out}")


def list_templates():
    if not TEMPLATES.exists():
        print("no templates yet")
        return
    for d in sorted(TEMPLATES.iterdir()):
        if (d / "template.json").exists():
            t = json.loads((d / "template.json").read_text(encoding="utf-8"))
            print(f"{d.name:24} {len(t.get('references', []))} refs  {t.get('description', '')[:70]}")


if __name__ == "__main__":
    a = sys.argv[1:]
    cmd = a[0] if a else "list"
    if cmd == "list":
        list_templates()
    elif cmd == "show":
        print(json.dumps(load(a[1]), indent=2))
    elif cmd == "new":
        new(a[1])
    elif cmd == "add-ref":
        add_ref(a[1], a[2:])
    elif cmd == "validate":
        sys.exit(1 if validate(a[1]) else 0)
    elif cmd == "preview":
        preview(a[1])
    else:
        print(__doc__)

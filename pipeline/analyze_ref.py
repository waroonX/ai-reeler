"""Analyze a reference video so a template can imitate its style.

Usage: python pipeline/analyze_ref.py <video> <out_dir>
Writes to out_dir:
  analysis.json   measurable facts: duration, cuts, shot lengths, speech pace, transcript, colors
  contact.jpg     grid of one keyframe per shot (for visual inspection of captions/layout/style)
  frames/         the individual keyframes (full 1080-wide, for close looks)
"""
import json
import re
import subprocess
import sys
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parent.parent


def sh(cmd, **kw):
    return subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace", **kw)


def probe(video: Path) -> dict:
    r = sh(["ffprobe", "-v", "error", "-show_entries", "format=duration:stream=codec_type,width,height,r_frame_rate",
            "-of", "json", str(video)])
    j = json.loads(r.stdout)
    v = next((s for s in j["streams"] if s["codec_type"] == "video"), {})
    num, den = (v.get("r_frame_rate", "30/1").split("/") + ["1"])[:2]
    return {
        "duration": round(float(j["format"]["duration"]), 2),
        "width": v.get("width"),
        "height": v.get("height"),
        "fps": round(float(num) / float(den or 1), 2),
        "has_audio": any(s["codec_type"] == "audio" for s in j["streams"]),
    }


def cuts(video: Path, threshold: float = 0.18) -> list[float]:
    # 0.18: hard cuts between similar-colored illustrations score only ~0.19
    r = sh(["ffmpeg", "-hide_banner", "-i", str(video), "-vf", f"select='gt(scene,{threshold})',showinfo", "-f", "null", "-"])
    return [round(float(t), 2) for t in re.findall(r"pts_time:([\d.]+)", r.stderr)]


def keyframes(video: Path, shots: list[tuple[float, float]], out: Path, max_frames: int = 12) -> list[Path]:
    out.mkdir(parents=True, exist_ok=True)
    for old in out.glob("*.jpg"):  # re-analysis must not mix in stale frames
        old.unlink()
    step = max(1, len(shots) // max_frames + (len(shots) % max_frames > 0))
    picked = shots[::step][:max_frames]
    paths = []
    for i, (a, b) in enumerate(picked):
        p = out / f"f{i:02d}_{(a + b) / 2:05.1f}s.jpg"
        sh(["ffmpeg", "-y", "-loglevel", "error", "-ss", f"{(a + b) / 2:.2f}", "-i", str(video), "-frames:v", "1",
            "-vf", "scale=1080:-2", "-q:v", "3", str(p)])
        if p.exists():
            paths.append(p)
    return paths


def contact_sheet(frames: list[Path], out: Path, cols: int = 4, w: int = 270):
    ims = [Image.open(f).convert("RGB") for f in frames]
    if not ims:
        return
    h = int(w * ims[0].height / ims[0].width)
    rows = (len(ims) + cols - 1) // cols
    sheet = Image.new("RGB", (cols * w, rows * h), "black")
    for i, im in enumerate(ims):
        sheet.paste(im.resize((w, h)), ((i % cols) * w, (i // cols) * h))
    sheet.save(out, quality=88)


def palette(frames: list[Path], n: int = 6) -> list[str]:
    if not frames:
        return []
    strip = Image.new("RGB", (64 * len(frames), 114))
    for i, f in enumerate(frames):
        strip.paste(Image.open(f).convert("RGB").resize((64, 114)), (i * 64, 0))
    q = strip.quantize(colors=n, method=Image.Quantize.MEDIANCUT)
    pal = q.getpalette()[: n * 3]
    counts = sorted(q.getcolors(), reverse=True)
    return ["#%02x%02x%02x" % tuple(pal[idx * 3: idx * 3 + 3]) for _, idx in counts]


def speech(video: Path, out: Path, duration: float) -> dict:
    wav = out / "audio16k.wav"
    sh(["ffmpeg", "-y", "-loglevel", "error", "-i", str(video), "-vn", "-ac", "1", "-ar", "16000", str(wav)])
    cap = out / "captions.json"
    r = sh(["node", "transcribe.mjs", str(wav), str(cap)], cwd=ROOT / "remotion", shell=sys.platform == "win32")
    if not cap.exists():
        return {"error": r.stderr[-500:]}
    tokens = json.loads(cap.read_text(encoding="utf-8"))
    text = "".join(t["text"] for t in tokens).strip()
    words = text.split()
    spoken_ms = sum(max(0, t["endMs"] - t["startMs"]) for t in tokens)
    first3 = "".join(t["text"] for t in tokens if t["startMs"] < 3000).strip()
    return {
        "transcript": text,
        "word_count": len(words),
        "words_per_second": round(len(words) / duration, 2) if duration else 0,
        "speech_coverage": round(spoken_ms / 1000 / duration, 2) if duration else 0,
        "hook_first_3s": first3,
        "first_word_at": round(tokens[0]["startMs"] / 1000, 2) if tokens else None,
    }


def analyze(video: Path, out: Path) -> dict:
    out.mkdir(parents=True, exist_ok=True)
    info = probe(video)
    c = []
    for t in cuts(video):
        # ignore flicker (<0.4 s apart) and end-of-video fades/black tails (<0.6 s before the end)
        if 0.2 < t < info["duration"] - 0.6 and (not c or t - c[-1] >= 0.4):
            c.append(t)
    bounds = [0.0] + c + [info["duration"]]
    shots = [(bounds[i], bounds[i + 1]) for i in range(len(bounds) - 1)]
    lens = [round(b - a, 2) for a, b in shots]
    frames = keyframes(video, shots, out / "frames")
    contact_sheet(frames, out / "contact.jpg")
    result = {
        "source": video.name,
        **info,
        "aspect": f"{info['width']}x{info['height']}",
        "is_vertical": bool(info["height"] and info["width"] and info["height"] > info["width"]),
        "cuts_at": c,
        "shot_count": len(shots),
        "avg_shot_seconds": round(sum(lens) / len(lens), 2),
        "shot_lengths": lens,
        "palette": palette(frames),
        "keyframes": [f.name for f in frames],
        "speech": speech(video, out, info["duration"]) if info["has_audio"] else None,
    }
    (out / "analysis.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
    return result


if __name__ == "__main__":
    r = analyze(Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve())
    s = r.get("speech") or {}
    print(f"{r['source']}: {r['duration']}s {r['aspect']}, {r['shot_count']} shots (avg {r['avg_shot_seconds']}s), "
          f"{s.get('words_per_second', '-')} words/s, palette {r['palette']}")

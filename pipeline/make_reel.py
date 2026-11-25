"""Topic -> finished 9:16 MP4.

Usage: uv run python pipeline/make_reel.py "topic" [--seconds 25] [--scenes 5] [--voice af_heart]
                                           [--no-images] [--reuse-script path/to/script.json]
"""
import argparse
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

import numpy as np
import soundfile as sf
from kokoro_onnx import Kokoro

sys.path.insert(0, str(Path(__file__).parent))
from images import make_image  # noqa: E402
from script import generate_script  # noqa: E402
from textnorm import normalize  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
VOICES = ROOT.parent / "voices"
CLONE_PY = ROOT.parent / "envs" / "chatterbox" / "Scripts" / "python.exe"
FPS = 30
GAP = 0.22  # seconds of silence between scenes (after trimming each scene's own silence)


def trim(samples, sr, thresh=0.008, keep=0.04):
    """Strip leading/trailing silence so every scene gap is the same length."""
    idx = np.where(np.abs(samples) > thresh)[0]
    if len(idx) == 0:
        return samples
    k = int(keep * sr)
    return samples[max(0, idx[0] - k): idx[-1] + k]


def run(cmd, cwd=None):
    print("  $", " ".join(map(str, cmd)))
    subprocess.run(cmd, cwd=cwd, check=True, shell=sys.platform == "win32")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("topic")
    ap.add_argument("--seconds", type=int, default=25)
    ap.add_argument("--scenes", type=int, default=5)
    ap.add_argument("--voice", default="af_heart", help="Kokoro voice id")
    ap.add_argument("--clone", help="name of a saved voice in E:/Ai Reels/voices (your own voice)")
    ap.add_argument("--no-images", action="store_true")
    ap.add_argument("--reuse-script")
    a = ap.parse_args()

    slug = re.sub(r"[^a-z0-9]+", "-", a.topic.lower()).strip("-")[:40]
    out = ROOT / "output" / slug
    (out / "images").mkdir(parents=True, exist_ok=True)

    print("[1/5] script")
    if a.reuse_script:
        script = json.loads(Path(a.reuse_script).read_text(encoding="utf-8"))
    else:
        script = generate_script(a.topic, a.seconds, a.scenes)
    (out / "script.json").write_text(json.dumps(script, indent=2), encoding="utf-8")

    print("[2/5] voiceover" + (f" (cloned: {a.clone})" if a.clone else f" (kokoro: {a.voice})"))
    m = ROOT / "models" / "kokoro"
    kokoro = None if a.clone else Kokoro(str(m / "kokoro-v1.0.onnx"), str(m / "voices-v1.0.bin"))
    sr = 24000

    def synth_clone():
        ref = VOICES / f"{a.clone}.wav"
        if not ref.exists():
            sys.exit(f"Voice '{a.clone}' not found at {ref}. Run: uv run python pipeline/voice.py add {a.clone} <recording>")
        tmp = out / "clone"
        tmp.mkdir(exist_ok=True)
        jobs = [{"text": normalize(s["narration"]), "out": str(tmp / f"s{i}.wav")} for i, s in enumerate(script["scenes"])]
        (tmp / "jobs.json").write_text(json.dumps(jobs), encoding="utf-8")
        env = {**os.environ, "TQDM_DISABLE": "1", "HF_HOME": str(ROOT.parent / "cache" / "huggingface")}
        subprocess.run([str(CLONE_PY), str(Path(__file__).parent / "clone_tts.py"), str(ref), str(tmp / "jobs.json")], check=True, env=env)
        chunks, t = [], 0.0
        for j, s in zip(jobs, script["scenes"]):
            samples, sr_ = sf.read(j["out"], dtype="float32")
            samples = trim(samples, sr_)
            dur = len(samples) / sr_
            chunks.append((samples, dur, s))
            t += dur + GAP
        return chunks, sr_, t

    def synth_all(speed):
        chunks, scenes, t = [], [], 0.0
        for s in script["scenes"]:
            samples, sr_ = kokoro.create(normalize(s["narration"]), voice=a.voice, speed=speed, lang="en-us")
            samples = trim(samples, sr_)
            dur = len(samples) / sr_
            chunks.append((samples, dur, s))
            t += dur + GAP
        return chunks, sr_, t

    if a.clone:
        chunks_raw, sr, est = synth_clone()
    else:
        chunks_raw, sr, est = synth_all(1.0)
    if not a.clone and est > a.seconds + 4:  # too long: speed up narration (max 1.3x)
        speed = min(1.3, est / (a.seconds + 2))
        print(f"  {est:.1f}s too long, re-synth at speed {speed:.2f}")
        chunks_raw, sr, est = synth_all(speed)
    chunks, scenes, t = [], [], 0.0
    for samples, dur, s in chunks_raw:
        pad = np.zeros(int(GAP * sr), dtype=samples.dtype)
        chunks += [samples, pad]
        scenes.append({"start": t, "dur": dur + GAP, "text": s["on_screen_text"], "prompt": s["image_prompt"]})
        t += dur + GAP
    audio = np.concatenate(chunks)
    sf.write(out / "voice.wav", audio, sr)
    total = t + 0.4
    print(f"  total {total:.1f}s")
    if not 15 <= total <= 40:
        print("  WARNING: outside the 20-30s target; adjust --seconds/--scenes")

    print("[3/5] captions")
    run(["ffmpeg", "-y", "-loglevel", "error", "-i", out / "voice.wav", "-ar", "16000", "-ac", "1", out / "voice16k.wav"])
    run(["node", "transcribe.mjs", out / "voice16k.wav", out / "captions.json"], cwd=ROOT / "remotion")

    print("[4/5] images")
    for i, s in enumerate(scenes):
        img = out / "images" / f"scene{i}.jpg"
        ok = (not a.no_images) and (img.exists() or make_image(s["prompt"], img, seed=i + 1))
        s["image"] = f"images/scene{i}.jpg" if ok else None
        print(f"  scene {i}: {'ok' if ok else 'gradient fallback'}")

    print("[5/5] render")
    props = {
        "title": script["title"],
        "totalFrames": int(total * FPS),
        "audio": "voice.wav",
        "scenes": [
            {
                "startFrame": int(s["start"] * FPS),
                "durationFrames": max(1, int(round(s["dur"] * FPS))),
                "text": s["text"],
                "image": s["image"],
            }
            for s in scenes
        ],
        "captions": json.loads((out / "captions.json").read_text(encoding="utf-8")),
    }
    (out / "props.json").write_text(json.dumps(props), encoding="utf-8")
    final = out / "final.mp4"
    run(
        ["npx", "remotion", "render", "src/index.ts", "Reel", final, f"--props={out / 'props.json'}", f"--public-dir={out}"],
        cwd=ROOT / "remotion",
    )
    print(f"\nDone: {final}")


if __name__ == "__main__":
    main()




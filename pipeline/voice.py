"""Manage voices.

  uv run python pipeline/voice.py add <name> <recording.(m4a|mp3|wav)>   save your voice for cloning
  uv run python pipeline/voice.py list                                  list saved voices
  uv run python pipeline/voice.py samples ["text"]                      render Kokoro voices to compare
"""
import subprocess
import sys
from pathlib import Path

import soundfile as sf

ROOT = Path(__file__).resolve().parent.parent
VOICES = ROOT.parent / "voices"
SAMPLE = "Did you know octopuses have three hearts? Two pump blood to the gills, and one keeps the rest of the body going."
KOKORO_VOICES = ["af_heart", "af_bella", "af_nicole", "am_michael", "am_fenrir", "bm_george", "bf_emma"]


def add(name: str, src: str):
    VOICES.mkdir(parents=True, exist_ok=True)
    dst = VOICES / f"{name}.wav"
    # mono 24 kHz, cut silence at start, normalize loudness, keep at most 25 s
    subprocess.run(
        ["ffmpeg", "-y", "-loglevel", "error", "-i", src, "-ac", "1", "-ar", "24000",
         "-af", "silenceremove=start_periods=1:start_threshold=-45dB,loudnorm=I=-18:TP=-2,highpass=f=70",
         "-t", "25", str(dst)],
        check=True,
    )
    dur = sf.info(str(dst)).duration
    print(f"saved {dst} ({dur:.1f}s)")
    if dur < 8:
        print("WARNING: under 8 s. Clone quality improves a lot with 10-20 s of clear speech.")


def list_voices():
    for p in sorted(VOICES.glob("*.wav")):
        if not p.name.startswith("_"):
            print(f"{p.stem:20} {sf.info(str(p)).duration:5.1f}s")


def samples(text: str):
    sys.path.insert(0, str(Path(__file__).parent))
    from kokoro_onnx import Kokoro
    from textnorm import normalize

    m = ROOT / "models" / "kokoro"
    k = Kokoro(str(m / "kokoro-v1.0.onnx"), str(m / "voices-v1.0.bin"))
    out = ROOT / "output" / "_voice_samples"
    out.mkdir(parents=True, exist_ok=True)
    for v in KOKORO_VOICES:
        lang = "en-gb" if v.startswith("b") else "en-us"
        s, sr = k.create(normalize(text), voice=v, speed=1.0, lang=lang)
        sf.write(out / f"{v}.wav", s, sr)
        print(f"  {out / (v + '.wav')}")


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "list"
    if cmd == "add":
        add(sys.argv[2], sys.argv[3])
    elif cmd == "samples":
        samples(sys.argv[2] if len(sys.argv) > 2 else SAMPLE)
    else:
        list_voices()

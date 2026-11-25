"""Health check for the reel toolchain. Starts the Ollama server if it is not running.

Usage: uv run python pipeline/doctor.py
Exit code 0 = ready, 1 = something needs fixing (details printed).
NOTE: this file lives on E:, so it cannot report E: missing. The agent checks the drive first.
"""
import json
import os
import shutil
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BASE = ROOT.parent  # E:/Ai Reels
OLLAMA_EXE = BASE / "tools" / "ollama" / "ollama.exe"
MODEL = "qwen2.5:3b"
problems: list[str] = []


def ok(msg):
    print(f"  OK    {msg}")


def bad(msg, fix=""):
    print(f"  FAIL  {msg}" + (f"\n        fix: {fix}" if fix else ""))
    problems.append(msg)


def warn(msg):
    print(f"  WARN  {msg}")


def http_json(url, timeout=3):
    with urllib.request.urlopen(url, timeout=timeout) as r:
        return json.loads(r.read())


def main():
    print("Reel toolchain check")
    free = shutil.disk_usage(BASE).free / 1e9
    (ok if free > 5 else bad)(f"E: free space {free:.0f} GB")
    c_free = shutil.disk_usage("C:/").free / 1e9
    if c_free < 5:
        warn(f"C: only {c_free:.1f} GB free (nothing of ours should be growing there)")

    for tool in ("ffmpeg", "ffprobe", "node", "npx"):
        p = shutil.which(tool)
        ok(f"{tool}: {p}") if p else bad(f"{tool} not on PATH", "reinstall, see README")

    for f, what in [
        (ROOT / "models/kokoro/kokoro-v1.0.onnx", "Kokoro model"),
        (ROOT / "models/kokoro/voices-v1.0.bin", "Kokoro voices"),
        (ROOT / "models/whisper", "whisper.cpp"),
        (ROOT / "remotion/node_modules/remotion", "Remotion packages"),
    ]:
        ok(what) if f.exists() else bad(f"{what} missing at {f}")
    clone = BASE / "envs/chatterbox/Scripts/python.exe"
    ok("Chatterbox (voice cloning)") if clone.exists() else warn("Chatterbox env missing (only needed for --clone)")

    # Ollama: start the server if needed, with models on E:
    try:
        tags = http_json("http://localhost:11434/api/tags")
    except Exception:
        if not OLLAMA_EXE.exists():
            bad("Ollama not installed", f"expected {OLLAMA_EXE}")
            tags = None
        else:
            env = {**os.environ, "OLLAMA_MODELS": str(BASE / "ollama-models")}
            subprocess.Popen([str(OLLAMA_EXE), "serve"], env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                             creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
            tags = None
            for _ in range(20):
                time.sleep(0.5)
                try:
                    tags = http_json("http://localhost:11434/api/tags")
                    print("  ...   started Ollama server")
                    break
                except Exception:
                    pass
            if tags is None:
                bad("Ollama server would not start")
    if tags is not None:
        names = [m["name"] for m in tags.get("models", [])]
        if MODEL in names:
            ok(f"Ollama up, {MODEL} available")
        else:
            bad(f"Ollama up but {MODEL} missing (has: {names})",
                f'set OLLAMA_MODELS="{BASE / "ollama-models"}" before starting Ollama, or: ollama pull {MODEL}')

    try:
        urllib.request.urlopen("https://image.pollinations.ai/", timeout=6)
        ok("internet / image service reachable")
    except Exception as e:
        code = getattr(e, "code", None)
        ok("internet / image service reachable") if code else warn(f"image service unreachable ({e}); reels will use gradients")

    tdir = BASE / "templates"
    n = len(list(tdir.glob("*/template.json"))) if tdir.exists() else 0
    print(f"  INFO  {n} template(s) in {tdir}")
    print("READY" if not problems else f"NOT READY: {len(problems)} problem(s)")
    sys.exit(1 if problems else 0)


if __name__ == "__main__":
    main()

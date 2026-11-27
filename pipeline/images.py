"""Image providers behind one interface. Default: Pollinations (free, no key)."""
import time
import urllib.parse
from pathlib import Path

import requests

STYLE = ", flat vector illustration, bold colors, clean shapes, vertical composition, no text, no watermark"


def pollinations(prompt: str, out: Path, seed: int = 1, style: str = STYLE, model: str | None = None) -> bool:
    url = (
        "https://image.pollinations.ai/prompt/"
        + urllib.parse.quote(prompt + style)
        + f"?width=1080&height=1920&nologo=true&seed={seed}"
        + (f"&model={model}" if model else "")
    )
    for attempt in range(4):
        try:
            r = requests.get(url, timeout=120)
            if r.ok and r.headers.get("content-type", "").startswith("image"):
                out.write_bytes(r.content)
                return True
            if r.status_code == 402:  # free tier: 1 image / 45 s per IP
                print("    rate limited, waiting 46s...", flush=True)
                time.sleep(46)
                continue
        except requests.RequestException:
            time.sleep(5)
    return False

def _clean(out: Path) -> None:
    """Crop the provider watermark strip off the bottom and rescale to a full 1080x1920 frame."""
    import subprocess
    tmp = out.with_suffix(".tmp.jpg")
    r = subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(out), "-vf",
                        "crop=iw:ih*0.93:0:0,scale=-2:1920:flags=lanczos,crop=1080:1920", "-q:v", "2", str(tmp)])
    if r.returncode == 0 and tmp.exists():
        tmp.replace(out)


PROVIDERS = {"pollinations": pollinations}


def make_image(prompt: str, out: Path, provider: str = "pollinations", seed: int = 1, style: str | None = None, model: str | None = None) -> bool:
    """Returns False on failure; the Remotion scene falls back to an animated gradient."""
    st = (", " + style) if style else STYLE
    ok = PROVIDERS[provider](prompt, out, seed, st, model) if provider == "pollinations" else PROVIDERS[provider](prompt, out, seed, st)
    if ok:
        _clean(out)
    return ok


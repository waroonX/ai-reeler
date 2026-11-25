"""Image providers behind one interface. Default: Pollinations (free, no key)."""
import time
import urllib.parse
from pathlib import Path

import requests

STYLE = ", flat vector illustration, bold colors, clean shapes, vertical composition, no text, no watermark"


def pollinations(prompt: str, out: Path, seed: int = 1, style: str = STYLE) -> bool:
    url = (
        "https://image.pollinations.ai/prompt/"
        + urllib.parse.quote(prompt + style)
        + f"?width=1080&height=1920&nologo=true&seed={seed}"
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

PROVIDERS = {"pollinations": pollinations}


def make_image(prompt: str, out: Path, provider: str = "pollinations", seed: int = 1, style: str | None = None) -> bool:
    """Returns False on failure; the Remotion scene falls back to an animated gradient."""
    return PROVIDERS[provider](prompt, out, seed, (", " + style) if style else STYLE)


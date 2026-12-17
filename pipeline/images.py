"""Image providers behind one interface. Auto: Cloudflare Workers AI if keys are in .env, else Pollinations (free, no key)."""
import base64
import os
import subprocess
import time
import urllib.parse
from pathlib import Path

import requests

try:
    from dotenv import load_dotenv
    load_dotenv(Path(__file__).resolve().parent.parent / ".env")
except ImportError:
    pass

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


CF_DEFAULT_MODEL = "@cf/black-forest-labs/flux-1-schnell"


def cloudflare(prompt: str, out: Path, seed: int = 1, style: str = STYLE, model: str | None = None) -> bool:
    """Cloudflare Workers AI. Needs CF_ACCOUNT_ID and CF_API_TOKEN (Workers AI: Edit) in .env."""
    acct, tok = os.environ.get("CF_ACCOUNT_ID"), os.environ.get("CF_API_TOKEN")
    if not acct or not tok:
        return False
    model = model or CF_DEFAULT_MODEL
    body = {"prompt": prompt + style}
    form = None
    if "flux-1-schnell" in model:
        body["steps"] = 4
    elif "flux-2" in model:  # FLUX.2 (dev / klein) takes multipart form fields, 768x1344 portrait; scaled up by _fit
        form = {"prompt": (None, body["prompt"]), "width": (None, "768"), "height": (None, "1344")}
    else:  # SDXL / Leonardo / DreamShaper accept a portrait size
        body.update(width=1024, height=1792, seed=seed)
    try:
        r = requests.post(f"https://api.cloudflare.com/client/v4/accounts/{acct}/ai/run/{model}",
                          headers={"Authorization": f"Bearer {tok}"}, timeout=180,
                          **({"files": form} if form else {"json": body}))
        if r.headers.get("content-type", "").startswith("image"):
            out.write_bytes(r.content)
        else:
            img = r.json().get("result", {}).get("image")
            if not img:
                errs = str(r.json().get("errors") or r.text)
                if "4006" in errs or "daily free allocation" in errs:
                    print("    !! CLOUDFLARE DAILY QUOTA USED UP (resets 00:00 UTC = 05:30 IST). Not retrying.", flush=True)
                else:
                    print("    cloudflare error:", errs[:200], flush=True)
                return False
            out.write_bytes(base64.b64decode(img))
        return True
    except (requests.RequestException, ValueError):
        return False


def _fit(out: Path) -> None:
    """Center-crop/scale any image to exactly 1080x1920 (no watermark crop)."""
    tmp = out.with_suffix(".tmp.jpg")
    r = subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(out), "-vf",
                        "scale=1080:1920:force_original_aspect_ratio=increase:flags=lanczos,crop=1080:1920", "-q:v", "2", str(tmp)])
    if r.returncode == 0 and tmp.exists():
        tmp.replace(out)

def _clean(out: Path) -> None:
    """Crop the provider watermark strip off the bottom and rescale to a full 1080x1920 frame."""
    import subprocess
    tmp = out.with_suffix(".tmp.jpg")
    r = subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(out), "-vf",
                        "crop=iw:ih*0.93:0:0,scale=-2:1920:flags=lanczos,crop=1080:1920", "-q:v", "2", str(tmp)])
    if r.returncode == 0 and tmp.exists():
        tmp.replace(out)


def make_image(prompt: str, out: Path, provider: str = "auto", seed: int = 1, style: str | None = None, model: str | None = None, fallback: bool = True) -> bool:
    """provider: auto | cloudflare | pollinations. `model` is a Pollinations model, or a Cloudflare model when
    it starts with @cf/. Returns False on failure; the Remotion scene falls back to an animated gradient."""
    st = (", " + style) if style else STYLE
    cf_model = model if model and model.startswith("@cf/") else None
    if provider in ("auto", "cloudflare") and os.environ.get("CF_API_TOKEN"):
        if cloudflare(prompt, out, seed, st, cf_model):
            _fit(out)
            return True
        if provider == "cloudflare" or not fallback:
            return False
        print("    !! falling back to Pollinations (lower quality, review this image carefully)", flush=True)
    ok = pollinations(prompt, out, seed, st, None if cf_model else model)
    if ok:
        _clean(out)
    return ok

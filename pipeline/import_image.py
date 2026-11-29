"""Use your own image (e.g. from ChatGPT) as a scene background.

Usage: uv run python pipeline/import_image.py <slug> <scene-index> <image-file> [--move]
Fits the picture to 1080x1920 (center crop, no stretching) and saves it as output/<slug>/images/scene<N>.jpg.
make_reel.py reuses an existing scene image instead of generating one, so just re-run `reel.ps1 make ... --reuse-script`.
"""
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def main() -> None:
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    if len(args) != 3:
        sys.exit(__doc__)
    slug, idx, src = args[0], int(args[1]), Path(args[2])
    out = Path(slug) if Path(slug).exists() else ROOT / "output" / slug
    dest = out / "images" / f"scene{idx}.jpg"
    dest.parent.mkdir(parents=True, exist_ok=True)
    r = subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(src), "-vf",
                        "scale=1080:1920:force_original_aspect_ratio=increase:flags=lanczos,crop=1080:1920",
                        "-q:v", "2", str(dest)])
    if r.returncode != 0:
        sys.exit("ffmpeg failed")
    if "--move" in sys.argv:
        shutil.move(str(src), str(out / "images" / f"original_scene{idx}{src.suffix}"))
    print(f"wrote {dest}")


if __name__ == "__main__":
    main()

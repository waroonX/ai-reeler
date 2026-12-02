"""Make a review sheet: every scene image next to the narration line it must illustrate.

Usage: uv run python pipeline/review_images.py <slug>   -> output/<slug>/image_review.png
Look at it and judge each image against its own sentence (see docs/image-prompting.md).
"""
import json
import sys
import textwrap
from pathlib import Path

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parent.parent


def main() -> None:
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    out = Path(sys.argv[1]) if Path(sys.argv[1]).exists() else ROOT / "output" / sys.argv[1]
    scenes = json.loads((out / "script_final.json").read_text(encoding="utf-8"))["scenes"]
    W, H, T, per_row = 270, 480, 90, 7
    rows = (len(scenes) + per_row - 1) // per_row
    sheet = Image.new("RGB", (W * min(per_row, len(scenes)), (H + T) * rows), (20, 20, 24))
    d = ImageDraw.Draw(sheet)
    for i, s in enumerate(scenes):
        x, y = (i % per_row) * W, (i // per_row) * (H + T)
        p = out / "images" / f"scene{i}.jpg"
        if p.exists():
            sheet.paste(Image.open(p).convert("RGB").resize((W, H)), (x, y))
        else:
            d.text((x + 10, y + 10), "MISSING", fill=(255, 80, 80))
        d.text((x + 6, y + H + 4), f"{i}: " + "\n".join(textwrap.wrap(s["narration"], 40))[:140], fill=(235, 235, 235))
    dest = out / "image_review.png"
    sheet.save(dest)
    print(dest)


if __name__ == "__main__":
    main()

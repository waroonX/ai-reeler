"""Regenerate specific scene images from script_final.json.

Usage: uv run python pipeline/regen_images.py <slug> [scene-index ...]
With no indexes, only scenes whose image is missing are generated. Old images move to images/old/.
Uses the template in E:/Ai Reels/templates/<template> (default red-box), set with --template NAME.
"""
import json
import shutil
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(Path(__file__).parent))
import images  # noqa: E402


def main() -> None:
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    tpl_name = "red-box"
    if "--template" in sys.argv:
        tpl_name = sys.argv[sys.argv.index("--template") + 1]
        args = [a for a in args if a != tpl_name]
    model_override = None  # --model @cf/...: use this Cloudflare model instead of the template's images.model
    if "--model" in sys.argv:
        model_override = sys.argv[sys.argv.index("--model") + 1]
        args = [a for a in args if a != model_override]
    if not args:
        sys.exit(__doc__)
    out = Path(args[0]) if Path(args[0]).exists() else ROOT / "output" / args[0]
    only = [int(x) for x in args[1:]]
    tpl = json.loads((ROOT.parent / "templates" / tpl_name / "template.json").read_text(encoding="utf-8"))
    scenes = json.loads((out / "script_final.json").read_text(encoding="utf-8"))["scenes"]
    (out / "images" / "old").mkdir(parents=True, exist_ok=True)
    for i, s in enumerate(scenes):
        img = out / "images" / f"scene{i}.jpg"
        if only and i not in only:
            continue
        if only and img.exists():
            shutil.move(str(img), str(out / "images" / "old" / f"scene{i}_{int(time.time())}.jpg"))
        for attempt in range(4):
            if img.exists():
                break
            images.make_image(s["image_prompt"], img, provider=tpl["images"].get("provider", "auto"), seed=i + 1 + attempt * 10,
                              style=tpl["images"]["style"], model=model_override or tpl["images"].get("model"), fallback=False)
            if not img.exists() and not __import__("os").environ.get("CF_API_TOKEN"):
                break
        print(f"scene {i}:", "ok" if img.exists() else "FAILED", flush=True)


if __name__ == "__main__":
    main()

"""Write output/<slug>/socials.txt: copy-paste title/description/tags for YouTube Shorts, Instagram Reels,
Snapchat Spotlight, checked against pipeline/platforms.json.

Usage: uv run python pipeline/socials.py <slug>
The script.json may carry a "socials" block (the reeler agent writes it):
  {"youtube": {"title", "description", "hashtags": [], "tags": []},
   "instagram": {"caption", "hashtags": []},
   "spotlight": {"caption", "topics": []}}
Without it a plain version is built from the title and narration.
"""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RULES = json.loads((Path(__file__).parent / "platforms.json").read_text(encoding="utf-8"))


def tag(t: str) -> str:
    t = re.sub(r"[^A-Za-z0-9_]", "", str(t).lstrip("#"))
    return "#" + t if t else ""


def tags(lst, limit=None):
    seen, out = set(), []
    for t in map(tag, lst or []):
        if t and t.lower() not in seen:
            seen.add(t.lower())
            out.append(t)
    return out[:limit] if limit else out


def build(out: Path) -> str:
    script = json.loads((out / "script.json").read_text(encoding="utf-8"))
    sc = script.get("socials") or {}
    title = script.get("title", out.name)
    warn: list = []
    credit = ""
    if (out / "music.txt").exists():
        credit = (out / "music.txt").read_text(encoding="utf-8").strip()
    first_line = script["scenes"][0]["narration"] if script.get("scenes") else title
    base_tags = tags(sc.get("youtube", {}).get("hashtags") or sc.get("instagram", {}).get("hashtags") or [])

    # ---- YouTube Shorts
    r = RULES["youtube_shorts"]
    y = sc.get("youtube", {})
    yt_title = y.get("title") or title
    yt_tags = tags(y.get("hashtags") or base_tags, r["hashtags_hard_max"])
    if len(yt_tags) > r["hashtags_ideal_max"]:
        warn.append(f"YouTube: {len(yt_tags)} hashtags, {r['hashtags_ideal_max']} or fewer is better.")
    yt_desc = (y.get("description") or first_line).strip()
    yt_body = yt_desc + ("\n\n" + credit if credit else "") + "\n\n" + " ".join(yt_tags)
    if len(yt_title) > r["title_max"]:
        warn.append(f"YouTube title is {len(yt_title)} chars (max {r['title_max']}); shorten it.")
    elif len(yt_title) > r["title_ideal"]:
        warn.append(f"YouTube title is {len(yt_title)} chars; the Shorts feed cuts it near {r['title_ideal']}.")
    if len(yt_body) > r["description_max"]:
        warn.append(f"YouTube description is {len(yt_body)} chars (max {r['description_max']}).")
    kw, used = [], 0
    for k in y.get("tags") or []:
        if used + len(k) + 1 <= r["tags_max_chars"]:
            kw.append(k)
            used += len(k) + 1

    # ---- Instagram Reels
    r = RULES["instagram_reels"]
    ig = sc.get("instagram", {})
    ig_all = tags(ig.get("hashtags") or base_tags)
    ig_tags = ig_all[: r["hashtags_hard_max"]]
    if len(ig_all) > len(ig_tags):
        warn.append(f"Instagram: dropped {len(ig_all) - len(ig_tags)} hashtag(s), the limit is {r['hashtags_hard_max']}.")
    ig_cap = (ig.get("caption") or first_line).strip()
    ig_body = ig_cap + ("\n\n" + credit if credit else "") + "\n\n" + " ".join(ig_tags)
    if len(ig_body) > r["caption_max"]:
        warn.append(f"Instagram caption is {len(ig_body)} chars (max {r['caption_max']}).")

    # ---- Snapchat Spotlight
    r = RULES["snapchat_spotlight"]
    sp = sc.get("spotlight", {})
    sp_cap = (sp.get("caption") or title).strip()
    sp_tags = tags(sp.get("topics") or base_tags, r["topics_max"])

    def sp_line():
        return (sp_cap + " " + " ".join(sp_tags)).strip()

    while len(sp_line()) > r["caption_max"] and sp_tags:
        sp_tags.pop()
        warn.append("Spotlight: dropped a topic to fit 160 characters.")
    if len(sp_line()) > r["caption_max"]:
        sp_cap = sp_cap[: r["caption_max"] - 1].rstrip() + "."
        warn.append("Spotlight: caption cut to 160 characters.")
    sp_text = sp_line()

    def tips(key):
        return "\n".join("  - " + t for t in RULES[key]["tips"])

    lines = [
        f"SOCIALS for: {title}",
        f"Generated against platform rules checked {RULES['checked']} (pipeline/platforms.json).",
        f"Cover image: {out / 'thumbnail.png'}",
        "",
        "=" * 64, "YOUTUBE SHORTS", "=" * 64,
        f"TITLE ({len(yt_title)}/{RULES['youtube_shorts']['title_max']}):", yt_title, "",
        f"DESCRIPTION ({len(yt_body)}/{RULES['youtube_shorts']['description_max']}):", yt_body, "",
        f"TAGS field ({used}/{RULES['youtube_shorts']['tags_max_chars']}, optional, low weight):", ", ".join(kw) or "(none)", "",
        "Rules:", tips("youtube_shorts"), "",
        "=" * 64, "INSTAGRAM REELS", "=" * 64,
        f"CAPTION ({len(ig_body)}/{RULES['instagram_reels']['caption_max']}):", ig_body, "",
        "Rules:", tips("instagram_reels"), "",
        "=" * 64, "SNAPCHAT SPOTLIGHT", "=" * 64,
        f"CAPTION incl. topics ({len(sp_text)}/{RULES['snapchat_spotlight']['caption_max']}):", sp_text, "",
        "Rules:", tips("snapchat_spotlight"), "",
    ]
    if warn:
        lines += ["=" * 64, "WARNINGS", "=" * 64] + ["  ! " + w for w in warn]
    text = "\n".join(lines) + "\n"
    (out / "socials.txt").write_text(text, encoding="utf-8")
    for w in warn:
        print("  " + w)
    return text


if __name__ == "__main__":
    d = Path(sys.argv[1])
    d = d if d.exists() else ROOT / "output" / sys.argv[1]
    build(d)
    print(f"wrote {d / 'socials.txt'}")

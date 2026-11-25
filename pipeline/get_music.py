"""Download curated Mixkit tracks into E:/Ai Reels/music/<mood>/ and write catalog.json."""
import json
import re
import subprocess
import sys
import urllib.request
from pathlib import Path

DEST = Path(r"E:\Ai Reels\music")
LICENSE = {
    "name": "Mixkit Stock Music Free License",
    "url": "https://mixkit.co/license/#musicFree",
    "summary": "Free for commercial and non-commercial projects, incl. any web/social media platform. "
               "Not allowed: CDs/DVDs, video games, TV/radio broadcast, remixing into music-only tracks, "
               "claiming as your own, or registering on Content ID / any rights-management service. "
               "If you get a claim, forward details to team@mixkit.co.",
}
TRACKS = {
    "reflective": [
        ("Silent Descent", "Eugenio Mininni", 614), ("Piano Reflections", "Ahjay Stelino", 22),
        ("Skyline", "Eugenio Mininni", 601), ("Sun and His Daughter", "Eugenio Mininni", 580),
        ("The Long Road", "Ahjay Stelino", 52), ("Ode to Loneliness", "Diego Nava", 520),
        ("Drawing the Sky", "Eugenio Mininni", 606), ("Staring at the Night Sky", "Alejandro Magana", 168),
        ("Rebecca on the Shore", "Eugenio Mininni", 545), ("The Farewell", "Eugenio Mininni", 546),
        ("Beautiful Dream", "Diego Nava", 493), ("River Flow", "Eugenio Mininni", 594),
        ("Classical vibes 5", "Grigoriy Nuzhny", 688), ("Tears of Joy", "Michael Ramir C.", 839),
    ],
    "peaceful": [
        ("Valley Sunset", "Alejandro Magana", 127), ("Vastness", "Andrew Ev", 184),
        ("Forest Mist Whispers", "Alejandro Magana", 148), ("Spirit in the Woods", "Alejandro Magana", 139),
        ("Deep Meditation", "Alejandro Magana", 109), ("Rest Now", "Eugenio Mininni", 584),
        ("Meditation", "Arulo", 441), ("Serene Moments", "Ahjay Stelino", 27),
        ("Mountains", "Andrew Ev", 187), ("Opalescent", "Eugenio Mininni", 593),
        ("Lonerism", "Alejandro Magana", 159),
    ],
    "hopeful": [
        ("A New Life", "Eugenio Mininni", 543), ("Home", "Eugenio Mininni", 551),
        ("Finding Myself", "Michael Ramir C.", 993), ("We'll Be Okay", "Michael Ramir C.", 1081),
        ("Possible Dreams", "Eugenio Mininni", 599), ("Discover", "Eugenio Mininni", 587),
        ("Fifth of February", "Michael Ramir C.", 1028),
    ],
}


def slug(s):
    return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")


def main():
    catalog = {"license": LICENSE, "source": "https://mixkit.co/free-stock-music/", "tracks": []}
    for mood, items in TRACKS.items():
        (DEST / mood).mkdir(parents=True, exist_ok=True)
        for title, artist, tid in items:
            url = f"https://assets.mixkit.co/music/{tid}/{tid}.mp3"
            out = DEST / mood / f"{slug(title)}.mp3"
            if not out.exists():
                req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
                with urllib.request.urlopen(req, timeout=60) as r:
                    if "audio" not in r.headers.get("Content-Type", ""):
                        print(f"  SKIP {title}: got {r.headers.get('Content-Type')}")
                        continue
                    out.write_bytes(r.read())
            p = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(out)],
                               capture_output=True, text=True)
            try:
                dur = round(float(p.stdout.strip()), 1)
            except ValueError:
                print(f"  BAD  {title}: not valid audio, removed")
                out.unlink()
                continue
            catalog["tracks"].append({
                "file": f"{mood}/{out.name}", "title": title, "artist": artist, "mood": mood,
                "duration": dur, "mixkit_id": tid, "download_url": url,
                "credit": f"\"{title}\" by {artist} (Mixkit)",
            })
            print(f"  ok   {mood:10} {title} ({dur}s, {out.stat().st_size // 1024} KB)")
    (DEST / "catalog.json").write_text(json.dumps(catalog, indent=2), encoding="utf-8")
    print(f"{len(catalog['tracks'])} tracks -> {DEST}")


if __name__ == "__main__":
    sys.exit(main())

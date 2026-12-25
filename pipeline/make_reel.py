"""Topic -> finished 9:16 MP4.

Usage: uv run python pipeline/make_reel.py "topic" [--template NAME] [--seconds 25] [--scenes 5]
                                           [--voice af_heart | --clone NAME] [--no-images]
                                           [--reuse-script path/to/script.json] [--out-name NAME]
                                           [--audio suno_track.mp3]   (use a finished voice+music track, e.g. from Suno)
A template (pipeline/templates.py) supplies defaults for everything; explicit flags override it.
"""
import argparse
import json
import os
import re
import subprocess
import sys
from pathlib import Path

import numpy as np
import soundfile as sf
from kokoro_onnx import Kokoro

sys.path.insert(0, str(Path(__file__).parent))
import templates  # noqa: E402
from images import make_image  # noqa: E402
from script import generate_script  # noqa: E402
import socials  # noqa: E402
from align import align_captions  # noqa: E402
from textnorm import normalize  # noqa: E402
import pron_check  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
VOICES = ROOT.parent / "voices"
CLONE_PY = ROOT.parent / "envs" / "chatterbox" / "Scripts" / "python.exe"
FPS = 30
GAP = 0.22  # seconds of silence between scenes (after trimming each scene's own silence)


def trim(samples, sr, thresh=0.008, keep=0.04):
    """Strip leading/trailing silence so every scene gap is the same length."""
    idx = np.where(np.abs(samples) > thresh)[0]
    if len(idx) == 0:
        return samples
    k = int(keep * sr)
    return samples[max(0, idx[0] - k): idx[-1] + k]


def run(cmd, cwd=None):
    print("  $", " ".join(map(str, cmd)), flush=True)
    subprocess.run(cmd, cwd=cwd, check=True, shell=sys.platform == "win32")


MUSIC = ROOT.parent / "music"


def pick_music(mu: dict, slug: str) -> dict | None:
    """Choose a track from the library: a fixed file, or a deterministic pick by mood."""
    cat_path = MUSIC / "catalog.json"
    if not cat_path.exists():
        print(f"  WARNING: no music library at {MUSIC}; rendering without music")
        return None
    cat = json.loads(cat_path.read_text(encoding="utf-8"))
    tracks = cat["tracks"]
    lic = cat["license"]["name"]
    if mu.get("file"):
        hit = [x for x in tracks if x["file"].replace("\\", "/") == mu["file"] or x["title"].lower() == mu["file"].lower()]
        if hit:
            return {**hit[0], "license": lic}
        print(f"  WARNING: music '{mu['file']}' not in catalog; picking by mood")
    pool = [x for x in tracks if x["mood"] == mu.get("mood", "peaceful")] or tracks
    import zlib
    return {**pool[zlib.crc32(slug.encode()) % len(pool)], "license": lic}


def mix_music(voice: Path, music: Path, out: Path, total: float, mu: dict):
    """Music bed under the voice: trimmed, faded in/out, ducked while the narrator speaks."""
    vol = float(mu.get("volume", 0.22))
    start = float(mu.get("start", 0))
    fin, fout = float(mu.get("fade_in", 1.5)), float(mu.get("fade_out", 2.5))
    duck = mu.get("duck", True)
    m = (f"[1:a]atrim={start}:{start + total},asetpts=PTS-STARTPTS,aresample=48000,aformat=channel_layouts=stereo,"
         f"afade=t=in:d={fin},afade=t=out:st={max(0, total - fout)}:d={fout},volume={vol}[m];"
         f"[0:a]aresample=48000,aformat=channel_layouts=stereo,apad=whole_dur={total},asplit[v1][v2];")
    if duck:
        m += "[m][v1]sidechaincompress=threshold=0.03:ratio=4:attack=30:release=600[md];[md][v2]"
    else:
        m += "[v1]anullsink;[m][v2]"
    m += f"amix=inputs=2:duration=first:normalize=0,loudnorm=I=-16:TP=-1.5:LRA=11,atrim=0:{total}[a]"
    run(["ffmpeg", "-y", "-loglevel", "error", "-i", voice, "-i", music, "-filter_complex", m, "-map", "[a]",
         "-ar", "48000", out])


def guidance_from(t: dict) -> str:
    s = t["script"]
    lines = [f"- Tone: {s['tone']}."]
    if s.get("structure"):
        lines.append("- Scene-by-scene structure: " + " | ".join(f"{i + 1}. {x}" for i, x in enumerate(s["structure"])))
    if s.get("hook_examples"):
        lines.append("- Hooks in this style (imitate the pattern, never copy): " + " / ".join(s["hook_examples"][:3]))
    if s.get("notes"):
        lines.append(f"- {s['notes']}")
    return "\n".join(lines)


def tail_burst(samples, sr, gap=0.8, thr_db=-40.0) -> bool:
    """True if a clip has a long silence in the middle followed by more speech (cloned voices sometimes repeat the last words)."""
    hop = int(sr * 0.02)
    n = len(samples) // hop
    if n < 10:
        return False
    rms = np.sqrt(np.mean(samples[: n * hop].reshape(n, hop) ** 2, axis=1) + 1e-12)
    speech = 20 * np.log10(rms) > thr_db
    idx = np.where(speech)[0]
    if len(idx) < 2:
        return False
    return bool(np.max(np.diff(idx)) * 0.02 >= gap)


def finish(out, slug, t, script, scenes, total, audio_file, use_images, cover_frames=None):
    """Images, thumbnail, render, socials: shared by the TTS path and the --audio path."""
    print("[4/6] images", flush=True)
    for i, s in enumerate(scenes):
        img = out / "images" / f"scene{i}.jpg"
        ok = use_images and (img.exists() or make_image(s["prompt"], img, provider=t["images"]["provider"],
                                                        seed=i + 1, style=t["images"]["style"], model=t["images"].get("model")))
        s["image"] = f"images/scene{i}.jpg" if ok else None
        print(f"  scene {i}: {'ok' if ok else 'gradient fallback'}", flush=True)

    print("[5/6] thumbnail + render", flush=True)
    cf = cover_frames if cover_frames is not None else int(t["video"].get("cover_frames", 12))  # thumbnail frames at the start (0 = off)
    ti = int(script.get("thumbnail_scene", 0))
    ti = ti if 0 <= ti < len(scenes) else 0
    cover = {"title": script.get("thumbnail_title") or script["title"], "highlight": script.get("thumbnail_highlight", ""),
             "image": scenes[ti]["image"], "style": t["style"]}
    th = t.get("thumbnail") or {}
    if th.get("layout"):
        cover["layout"] = th["layout"]
    for k in ("kicker", "subtitle", "focus"):  # spotlight layout extras, written per script
        if script.get(f"thumbnail_{k}"):
            cover[k] = script[f"thumbnail_{k}"]
    props = {
        "title": script["title"],
        "totalFrames": int(total * FPS) + cf,
        "cover": cover,
        "coverFrames": cf,
        "audio": audio_file,
        "scenes": [
            {"startFrame": int(s["start"] * FPS), "durationFrames": max(1, int(round(s["dur"] * FPS))),
             "text": s["text"], "image": s["image"], **({"textDelay": s["text_delay"]} if "text_delay" in s else {})}
            for s in scenes
        ],
        "captions": json.loads((out / "captions.json").read_text(encoding="utf-8")),
        "style": t["style"],
    }
    (out / "props.json").write_text(json.dumps(props), encoding="utf-8")
    (out / "thumb_props.json").write_text(json.dumps(cover), encoding="utf-8")
    run(["npx", "remotion", "still", "src/index.ts", "Thumbnail", out / "thumbnail.png",
         f"--props={out / 'thumb_props.json'}", f"--public-dir={out}", "--log=error"], cwd=ROOT / "remotion")
    run(["ffmpeg", "-y", "-loglevel", "error", "-i", out / "thumbnail.png", "-q:v", "2", out / "thumbnail.jpg"])
    final = out / "final.mp4"
    run(["npx", "remotion", "render", "src/index.ts", "Reel", final, f"--props={out / 'props.json'}",
         f"--public-dir={out}", "--log=error"], cwd=ROOT / "remotion")
    print("[6/6] socials", flush=True)
    socials.build(out)
    print(f"\nDone: {final}\nThumbnail: {out / 'thumbnail.png'}\nSocials: {out / 'socials.txt'}")


def prepare_audio(src, out, script, pron, t):
    """Use a finished voice+music track (e.g. from Suno): find the last spoken word with whisper, cut a few seconds
    after it (never leave a music-only tail), fade out, and time each scene from where its words are spoken."""
    import difflib
    src = Path(src)
    probe = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(src)],
                           capture_output=True, text=True, check=True).stdout.strip()
    src_dur = float(probe)
    run(["ffmpeg", "-y", "-loglevel", "error", "-i", src, "-ar", "16000", "-ac", "1", out / "voice16k.wav"])
    run(["node", "transcribe.mjs", out / "voice16k.wav", out / "captions_raw.json"], cwd=ROOT / "remotion")
    raw = json.loads((out / "captions_raw.json").read_text(encoding="utf-8"))
    # drop whisper's sound annotations such as "[MUSIC]" or "(soft music)"
    keep, skip = [], False
    for tok in raw:
        x = tok["text"]
        if "[" in x or "(" in x:
            skip = True
        if not skip:
            keep.append(tok)
        if "]" in x or ")" in x:
            skip = False
    # whisper sometimes hallucinates a stray word over the closing music (one token stretched over several seconds):
    # drop trailing punctuation and over-long tokens so the real last word decides where the track is cut
    while len(keep) > 1 and (not re.search(r"[A-Za-z0-9]", keep[-1]["text"]) or keep[-1]["endMs"] - keep[-1]["startMs"] > 2500):
        keep.pop()
    voice_end = keep[-1]["endMs"] / 1000
    # whisper.cpp spreads words evenly over each segment, so its word times run early (on a Suno track the first word
    # came out ~2 s early). The loudness of the track gives the real timing: where the voice first comes in, and where
    # each line starts again after a pause.
    a16, sr16 = sf.read(out / "voice16k.wav", dtype="float32")
    hop = int(sr16 * 0.05)
    nf = len(a16) // hop
    db = 20 * np.log10(np.sqrt((a16[: nf * hop].reshape(nf, hop) ** 2).mean(1)) + 1e-9)
    head = db[: int(15 / 0.05)]
    pk = db.max()

    def voice_rise(lo, hi):
        """Earliest time in [lo, hi] where the loudness jumps up to voice level after at least 0.3 s that was clearly
        quieter (a line starting after a pause or the voice entering over a soft music intro), or None."""
        for i in range(max(8, int(lo / 0.05)), min(nf, int(hi / 0.05) + 1)):
            if db[i] >= pk - 14 and db[i] - db[i - 6:i].max() >= 6:
                return i * 0.05
        return None

    # the voice entering is the first clear loud jump; music that fades in or decays softly at the start is not the voice
    onset = voice_rise(0.4, 15.0)
    if onset is None:
        onset = next((i * 0.05 for i, d in enumerate(head) if d >= head.max() - 24), 0.0)
    else:
        # the voice may already be speaking when the track starts, so the first jump found is really its second phrase:
        # true when the opening second is as loud as that phrase (a music intro is clearly quieter than the voice)
        k = int(round(onset / 0.05))
        level = float(np.percentile(db[k: k + 30], 80))
        if k >= 20 and float(np.percentile(db[:20], 80)) >= level - 4:
            onset = next((i * 0.05 for i in range(k) if db[i] >= level - 6), onset)
    intro = float(t["video"].get("audio_intro", 0.15))  # music kept before the voice comes in
    lead = max(0.0, onset - intro)  # the track is cut here (a long music-only start is removed)
    text_lead = t["video"].get("text_lead")  # seconds the text appears BEFORE the voice reads it (None = old behaviour)
    # a track that starts on the voice cannot have text before it: pad the start with a little silence so the first line's text can lead too
    pad = max(0.0, float(text_lead) + 0.1 - (onset - lead)) if text_lead is not None else 0.0

    def rise_near(tgt, lo=-0.3, hi=1.2):
        """Time of the sharpest jump in loudness (a line starting after a pause) near tgt, or None."""
        best, bi = 5.0, None
        for i in range(max(8, int((tgt + lo) / 0.05)), min(nf, int((tgt + hi) / 0.05) + 1)):
            if db[i] - db[i - 8:i].min() >= 8 and db[i] - db[i - 1] > best:
                best, bi = db[i] - db[i - 1], i
        return None if bi is None else bi * 0.05

    tail = float(t["video"].get("audio_tail", 3.5))
    fade = float(t["video"].get("audio_fade", 2.0))
    total = min(src_dur, voice_end + tail)
    print(f"  audio: {src_dur:.1f}s track, voice comes in at {onset:.1f}s, last word ends {voice_end:.1f}s -> "
          f"keep {lead:.1f}-{total:.1f}s, fade {fade:.1f}s")
    padf = f"adelay={int(pad * 1000)}:all=1," if pad > 0 else ""
    run(["ffmpeg", "-y", "-loglevel", "error", "-ss", f"{lead:.3f}", "-i", src, "-t", f"{total - lead + pad:.3f}", "-af",
         f"aresample=48000,aformat=channel_layouts=stereo,{padf}afade=t=out:st={max(0.0, total - lead + pad - fade):.3f}:d={fade}",
         "-ar", "48000", out / "mix.wav"])
    # scene starts: align all script letters against all heard letters, take the time of each scene's first letter
    wl, wtimes = [], []
    for tok in keep:
        L = re.sub(r"[^a-z0-9]", "", tok["text"].lower())
        span = max(1, tok["endMs"] - tok["startMs"])
        for k, c in enumerate(L):
            wl.append(c)
            wtimes.append(tok["startMs"] + span * k / len(L))
    sl, first_idx = "", []
    for sc in script["scenes"]:
        first_idx.append(len(sl))
        sl += re.sub(r"[^a-z0-9]", "", normalize(sc["narration"], pron).lower())
    at = [None] * len(sl)
    for x, y, n in difflib.SequenceMatcher(None, sl, "".join(wl), autojunk=False).get_matching_blocks():
        for k in range(n):
            at[x + k] = wtimes[y + k] / 1000
    est = []
    for fi in first_idx:
        j = fi
        while j < len(at) and at[j] is None:
            j += 1
        est.append(at[j] if j < len(at) else voice_end)
    starts = [onset]
    for w in est[1:]:
        r = voice_rise(w - 1.0, w + 1.0)  # earliest voice entry near whisper's estimate (it can be up to ~1 s off either way)
        if r is None:
            r = rise_near(w)
        x = r if r is not None else w + 0.3  # no clear restart in the audio: whisper runs early, so nudge later
        starts.append(max(x, starts[-1] + 1.0))
    print("  line starts in the track (whisper -> used):", [f"{w:.1f}->{x:.1f}" for w, x in zip(est, starts)])
    voice_at = [x - lead + pad for x in starts]  # when each line is spoken, in the cut track
    tl = float(text_lead) if text_lead is not None else 0.0
    starts = [0.0] + [max(x - tl, 0.0) for x in voice_at[1:]]  # scene (image + text) starts, in the cut track
    total = total - lead + pad
    scenes = []
    for i, sc in enumerate(script["scenes"]):
        end = starts[i + 1] if i + 1 < len(starts) else total
        s = {"start": starts[i], "dur": end - starts[i], "text": sc.get("narration" if t["video"].get("text_from") == "narration" else "on_screen_text", ""),
             "prompt": sc["image_prompt"], "narration": sc["narration"]}
        if text_lead is not None:  # text fades in exactly text_lead s before its line is spoken
            s["text_delay"] = int(round(max(0.0, voice_at[i] - tl - starts[i]) * FPS))
        scenes.append(s)
    shifted = [{**tok, "startMs": tok["startMs"] - (lead - pad) * 1000, "endMs": tok["endMs"] - (lead - pad) * 1000} for tok in keep]
    caps = align_captions(shifted, scenes, pron)
    (out / "captions.json").write_text(json.dumps(caps), encoding="utf-8")
    cover = int(t["video"].get("cover_frames", 12)) if text_lead is not None else max(int(t["video"].get("cover_frames", 12)), int(round(lead * FPS)))
    return scenes, total, cover


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("topic")
    ap.add_argument("--template", help="template name (E:/Ai Reels/templates/<name>)")
    ap.add_argument("--seconds", type=int)
    ap.add_argument("--scenes", type=int)
    ap.add_argument("--voice", help="Kokoro voice id")
    ap.add_argument("--clone", help="name of a saved voice in E:/Ai Reels/voices (your own voice)")
    ap.add_argument("--no-images", action="store_true")
    ap.add_argument("--reuse-script")
    ap.add_argument("--out-name", help="output folder name (default: from topic)")
    ap.add_argument("--audio", help="finished voice+music track (mp3/wav): replaces TTS and the music bed; trimmed after the last word and faded out")
    a = ap.parse_args()

    t = templates.load(a.template) if a.template else json.loads(json.dumps(templates.DEFAULT))
    seconds = a.seconds or t["video"]["seconds"]
    n_scenes = a.scenes or t["video"]["scenes"]
    v = t["voice"]
    clone = a.clone or (v.get("name") if v["engine"] == "clone" and not a.voice else None)
    voice = a.voice or (v["voice"] if v["engine"] == "kokoro" else "af_heart")
    base_speed = float(v.get("speed", 1.0))
    use_images = t["images"]["enabled"] and not a.no_images

    slug = a.out_name or re.sub(r"[^a-z0-9]+", "-", a.topic.lower()).strip("-")[:40]
    out = ROOT / "output" / slug
    (out / "images").mkdir(parents=True, exist_ok=True)
    print(f"template: {a.template or '(default)'} | {seconds}s, {n_scenes} scenes | output: {out}")

    print("[1/6] script", flush=True)
    if a.reuse_script:
        script = json.loads(Path(a.reuse_script).read_text(encoding="utf-8"))
    else:
        script = generate_script(a.topic, seconds, n_scenes, guidance=guidance_from(t),
                                 wps=t["script"]["words_per_second"])
    (out / "script.json").write_text(json.dumps(script, indent=2), encoding="utf-8")

    # per-quote mood (e.g. sad / warm / calm): picks the voice reference, emotion settings and music mood
    mood = script.get("mood")
    md = (t.get("moods") or {}).get(mood) if mood else None
    if mood and not md:
        print(f"  WARNING: mood '{mood}' not in template moods; using defaults")
    if md:
        if md.get("voice") and not a.voice and not a.clone:
            clone = md["voice"]
        if md.get("exaggeration") is not None:
            os.environ["CB_EXAGGERATION"] = str(md["exaggeration"])
        if md.get("cfg") is not None:
            os.environ["CB_CFG"] = str(md["cfg"])
        print(f"  mood: {mood} -> voice {clone}, exaggeration {md.get('exaggeration')}, cfg {md.get('cfg')}, music {md.get('music')}")

    pron = script.get("pronounce") or {}  # optional per-script pronunciation overrides
    pron_check.preflight(script, pron)  # terms to look up BEFORE the voice is rendered
    if a.audio:
        print("[2/6] audio track (no TTS, no music bed)", flush=True)
        scenes, total, cover = prepare_audio(a.audio, out, script, pron, t)
        finish(out, slug, t, script, scenes, total, "mix.wav", use_images, cover_frames=cover)
        return
    print("[2/6] voiceover" + (f" (cloned: {clone})" if clone else f" (kokoro: {voice})"), flush=True)
    m = ROOT / "models" / "kokoro"
    kokoro = None if clone else Kokoro(str(m / "kokoro-v1.0.onnx"), str(m / "voices-v1.0.bin"))

    def synth_clone():
        ref = VOICES / f"{clone}.wav"
        if not ref.exists():
            sys.exit(f"Voice '{clone}' not found at {ref}. Run: uv run python pipeline/voice.py add {clone} <recording>")
        tmp = out / "clone"
        tmp.mkdir(exist_ok=True)
        jobs = [{"text": normalize(s["narration"], pron), "out": str(tmp / f"s{i}.wav")} for i, s in enumerate(script["scenes"])]
        env = {**os.environ, "TQDM_DISABLE": "1", "HF_HOME": str(ROOT.parent / "cache" / "huggingface")}

        def run(todo):
            (tmp / "jobs.json").write_text(json.dumps(todo), encoding="utf-8")
            subprocess.run([str(CLONE_PY), str(Path(__file__).parent / "clone_tts.py"), str(ref), str(tmp / "jobs.json")],
                           check=True, env=env)

        def load(j):
            samples, sr_ = sf.read(j["out"], dtype="float32")
            samples = trim(samples, sr_)
            return samples, sr_, len(samples) / sr_

        # reuse lines already rendered (delete clone/sN.wav to redo one); render the rest
        run([j for j in jobs if not Path(j["out"]).exists()]) if any(not Path(j["out"]).exists() for j in jobs) else None
        # QA: cloned voices sometimes repeat or ramble on short lines. Re-render lines far longer than their word count suggests.
        for attempt in range(3):
            spw = sorted(load(j)[2] / max(1, len(j["text"].split())) for j in jobs)
            med = spw[len(spw) // 2]
            bad = [j for j in jobs if load(j)[2] > 1.6 * med * len(j["text"].split()) + 0.8 or tail_burst(load(j)[0], load(j)[1])]
            if not bad:
                break
            print(f"  voice QA: re-rendering {len(bad)} over-long line(s) (attempt {attempt + 1}): {[b['text'] for b in bad]}", flush=True)
            for b in bad:
                Path(b["out"]).unlink(missing_ok=True)
            run(bad)
        chunks, total = [], 0.0
        for j, s in zip(jobs, script["scenes"]):
            samples, sr_, dur = load(j)
            chunks.append((samples, dur, s))
            total += dur + GAP
        return chunks, sr_, total

    def synth_kokoro(speed):
        lang = "en-gb" if voice.startswith("b") else "en-us"
        chunks, total = [], 0.0
        for s in script["scenes"]:
            samples, sr_ = kokoro.create(normalize(s["narration"], pron), voice=voice, speed=speed, lang=lang)
            samples = trim(samples, sr_)
            dur = len(samples) / sr_
            chunks.append((samples, dur, s))
            total += dur + GAP
        return chunks, sr_, total

    if clone:
        chunks_raw, sr, est = synth_clone()
    else:
        chunks_raw, sr, est = synth_kokoro(base_speed)
        if est > 57:  # only squeeze when over the Shorts limit; otherwise keep the natural speaking speed
            speed = min(1.2, base_speed * est / 55)
            print(f"  {est:.1f}s too long, re-synth at speed {speed:.2f}")
            chunks_raw, sr, est = synth_kokoro(speed)
    gap = float(v.get("pause", GAP))  # silence between scenes
    lead = float(t["video"].get("lead_in", 0.0))  # music/picture before the first word
    tail = float(t["video"].get("tail", 0.4))  # hold after the last word
    text_key = "narration" if t["video"].get("text_from") == "narration" else "on_screen_text"
    chunks, scenes, tpos = [np.zeros(int(lead * sr), dtype=np.float32)], [], 0.0
    for i, (samples, dur, s) in enumerate(chunks_raw):
        chunks += [samples.astype(np.float32), np.zeros(int(gap * sr), dtype=np.float32)]
        extra = lead if i == 0 else 0.0  # first scene also covers the lead-in
        scenes.append({"start": tpos, "dur": dur + gap + extra, "text": s.get(text_key, ""), "prompt": s["image_prompt"],
                       "narration": s["narration"]})
        tpos += dur + gap + extra
    total = tpos + tail
    scenes[-1]["dur"] += tail
    voice_audio = np.concatenate(chunks)
    voice_audio = np.concatenate([voice_audio, np.zeros(max(0, int(total * sr) - len(voice_audio)), dtype=np.float32)])
    sf.write(out / "voice.wav", voice_audio, sr)
    print(f"  total {total:.1f}s")
    if not seconds - 8 <= total <= seconds + 8:
        print(f"  WARNING: {total:.1f}s is far from the {seconds}s target")

    print("[3/6] captions", flush=True)
    run(["ffmpeg", "-y", "-loglevel", "error", "-i", out / "voice.wav", "-ar", "16000", "-ac", "1", out / "voice16k.wav"])
    run(["node", "transcribe.mjs", out / "voice16k.wav", out / "captions_raw.json"], cwd=ROOT / "remotion")
    raw = json.loads((out / "captions_raw.json").read_text(encoding="utf-8"))
    pron_check.report(out, script, raw, pron)  # catches mispronounced / letter-spelled terms right after the render
    # show the script's own words (whisper only supplies timing), so "MoE" is never shown as "smoke E"
    caps = align_captions(raw, scenes, pron)
    (out / "captions.json").write_text(json.dumps(caps), encoding="utf-8")
    print(f"  {len(caps)} caption words aligned to the script")

    audio_file = "voice.wav"
    mu = dict(t.get("music", {}))
    if md and md.get("music"):
        mu["mood"] = md["music"]
    if md and md.get("music_volume") is not None:
        mu["volume"] = md["music_volume"]
    if mu.get("enabled"):
        track = pick_music(mu, slug)
        if track:
            print(f"  music: {track['title']} by {track['artist']} ({track['mood']})")
            mix_music(out / "voice.wav", MUSIC / track["file"], out / "mix.wav", total, mu)
            audio_file = "mix.wav"
            (out / "music.txt").write_text(f"Music: {track['credit']} - {track['license']}\n", encoding="utf-8")
    finish(out, slug, t, script, scenes, total, audio_file, use_images)


if __name__ == "__main__":
    main()

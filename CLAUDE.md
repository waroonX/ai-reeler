# ai-reeler

Local, free pipeline for 2D vertical AI reels (1080x1920, 20-30 s). Everything lives on the E: SSD under `E:\Ai Reels`; keep C: clean.

- Run everything via `reel.ps1` (sets cache/model env vars to E:): `doctor`, `make`, `template`, `voice`, `analyze`.
- The `reeler` agent (user-level, `~/.claude/agents/reeler.md`) makes reels, does quality checks, and builds templates from reference videos.
- Pipeline: `pipeline/script.py` (Ollama qwen2.5:3b) -> Kokoro TTS (or Chatterbox clone, separate env `E:\Ai Reels\envs\chatterbox`) -> whisper.cpp word timings (`remotion/transcribe.mjs`) -> Pollinations images -> Remotion `Reel` composition (`remotion/src/Reel.tsx`, style driven by template `style`).
- Templates: `E:\Ai Reels\templates\<name>\template.json`, outside git on purpose (reference videos are third-party content). Schema = `templates.DEFAULT` in `pipeline/templates.py`; style fields = `ReelStyle` in `Reel.tsx`. Keep those two in sync.
- E: is exFAT: no symlinks/junctions, git needs `safe.directory`, webpack cache is disabled.
- Windows PowerShell 5.1: write files as UTF-8 explicitly, or keep sources ASCII.
- Music library: `E:\Ai Reels\music\<mood>\*.mp3` + `catalog.json` (Mixkit free license, outside git). `pipeline/get_music.py` re-downloads it.

## Per-reel outputs
`output/<slug>/` also gets `thumbnail.png/.jpg` (title cover, also the first 0.4 s of the video, template key `video.cover_frames`)
and `socials.txt` (YouTube Shorts / Instagram Reels / Snapchat Spotlight copy checked against `pipeline/platforms.json`;
rebuild with `reel.ps1 socials <slug>`). Captions are aligned to the script text (`pipeline/align.py`); acronyms and
model sizes are normalised in `pipeline/textnorm.py` (per-script overrides: `"pronounce"` in script.json).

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

## Images: hybrid
Symbol/object scenes use the free Flux model (template `images.model`). Scenes with people look bad there, so generate those in the user's
ChatGPT via Claude in Chrome (always the SAME chat), download, and import: `uv run python pipeline/import_image.py <slug> <scene> <file> [--move]`
(center-crops to 1080x1920 into `output/<slug>/images/scene<N>.jpg`; make_reel reuses existing scene images).

## Image skills (.claude/skills, from hassancs91/claude-image-generation, MIT)
Pick the tool per scene:
- **level-2-image-generator** (Three.js, Windows port via headless Chrome): clean 3D objects/symbols (padlock, chip, bulb). Native 1080x1920, no AI artifacts. `scripts/render.mjs <scene.mjs> <out.png>`, then `pipeline/import_image.py`.
- **Cloudflare Workers AI** (`pipeline/images.py`, `images.provider: auto`): used first when `CF_ACCOUNT_ID` + `CF_API_TOKEN` (Workers AI: Edit) are in `.env`, else Pollinations Flux. Level-3 skill is the standalone CLI.
- **ChatGPT via Claude in Chrome** (same chat): scenes with people.
- **level-1-image-generator** (Pillow): designed cards, thumbnails, typographic/quote graphics.

## Standing QA rule (every reel, every template)
Always check the generated images (view each scene image; redo vague, off-topic, garbled or distorted ones) and check the voice and its fluency (whisper transcript vs script, phonemes of acronyms, odd pauses, speaking rate, no unwanted speed-up) before delivering. Say what was checked.
Image-to-speech match: one scene per sentence/idea (3-5 s each); each image must literally show what is being said at that moment, and every image is reviewed against its own narration line (not just for quality). Redo generic or decorative ones.
Image prompts: follow docs/image-prompting.md (one everyday recognisable object per scene, review each image against its own narration with `pipeline/review_images.py`, redo with `pipeline/regen_images.py`); the `image-prompter` agent does this.

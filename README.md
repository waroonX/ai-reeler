# ai-reeler
Free, local-first 2D AI reels (1080x1920, 20-30 s). Everything lives on the E: SSD under `E:\Ai Reels`.

## Use
```powershell
& "E:\Ai Reels\ai-reeler\reel.ps1" doctor                                        # health check
& "E:\Ai Reels\ai-reeler\reel.ps1" make "why honey never spoils" --template red-box
& "E:\Ai Reels\ai-reeler\reel.ps1" template add-ref my-style C:\path\ref1.mp4 C:\path\ref2.mp4
& "E:\Ai Reels\ai-reeler\reel.ps1" template preview my-style
```
Or ask Claude Code: "make a reel about X with the red-box template" / "make a template called Y from these videos"
(the `reeler` agent in `~/.claude/agents/reeler.md` does the work, fact-checks the script and warns if the SSD is unplugged).

## Pipeline
topic -> script (Ollama qwen2.5:3b, `pipeline/script.py`) -> voice (Kokoro, or your cloned voice via Chatterbox)
-> word timings (whisper.cpp) -> images (Pollinations, free) -> Remotion render (`remotion/src/Reel.tsx`).

## Templates
`E:\Ai Reels\templates\<name>\template.json` controls length, scene count, script tone/structure, voice, image style
and the full look (captions, headline, motion, overlay, mascot, progress bar). Templates and reference videos are
kept outside git on purpose.

## Layout on E:
- `tools\` ollama, ffmpeg, uv, python | `ollama-models\` | `envs\chatterbox\` | `cache\` (uv, npm, huggingface)
- `voices\` saved voices | `templates\` | `ai-reeler\` this repo (`models\`, `output\` are gitignored)
## License
Code: MIT (see LICENSE). Music, images, models and voices used at runtime are not part of this repo and keep their own licenses (e.g. Mixkit Stock Music Free License).

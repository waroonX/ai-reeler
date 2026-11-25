# ai-reeler
Free, local-first 2D AI reels (1080x1920, 20-30s). Everything lives on E:\Ai Reels.

- `remotion/` React -> MP4 renderer (`npx remotion render src/index.ts <CompId> out.mp4`)
- `pipeline/` Python (uv): `tts.py` Kokoro voiceover; scripts/images/orchestrator to come
- `models/` Kokoro + whisper.cpp (gitignored); `output/` renders (gitignored)
- Tools: `E:\Ai Reels\tools\{ollama,ffmpeg,uv}`; Ollama models in `E:\Ai Reels\ollama-models`
- Env vars (user): `OLLAMA_MODELS`, `UV_CACHE_DIR`, `npm_config_cache` -> E:

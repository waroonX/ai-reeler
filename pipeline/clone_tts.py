"""Voice-clone TTS with Chatterbox. Runs inside E:\\Ai Reels\\envs\\chatterbox (Python 3.11).

Usage: python clone_tts.py <reference.wav> <jobs.json>
jobs.json: [{"text": "...", "out": "path.wav"}, ...]
Options via env: CB_EXAGGERATION (0.25-1.0, default 0.5), CB_CFG (0.2-0.8, default 0.5)
"""
import json
import os
import sys
import time

import torch
import torchaudio
from chatterbox.tts import ChatterboxTTS

torch.set_num_threads(os.cpu_count() or 8)


def main():
    ref, jobs_path = sys.argv[1], sys.argv[2]
    jobs = json.load(open(jobs_path, encoding="utf-8"))
    t0 = time.time()
    model = ChatterboxTTS.from_pretrained(device="cpu")
    print(f"model loaded in {time.time() - t0:.0f}s", flush=True)
    ex = float(os.environ.get("CB_EXAGGERATION", 0.5))
    cfg = float(os.environ.get("CB_CFG", 0.5))
    for i, j in enumerate(jobs):
        t = time.time()
        wav = model.generate(j["text"], audio_prompt_path=ref, exaggeration=ex, cfg_weight=cfg)
        torchaudio.save(j["out"], wav, model.sr)
        print(f"  [{i + 1}/{len(jobs)}] {wav.shape[-1] / model.sr:.1f}s audio in {time.time() - t:.0f}s", flush=True)


if __name__ == "__main__":
    main()

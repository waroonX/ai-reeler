"""Generate a voiceover WAV with Kokoro. Usage: python pipeline/tts.py "text" out.wav [voice]"""
import sys
from pathlib import Path
import soundfile as sf
from kokoro_onnx import Kokoro

M = Path(__file__).resolve().parent.parent / "models" / "kokoro"

def synth(text: str, out: str, voice: str = "af_heart", speed: float = 1.0) -> float:
    k = Kokoro(str(M / "kokoro-v1.0.onnx"), str(M / "voices-v1.0.bin"))
    samples, sr = k.create(text, voice=voice, speed=speed, lang="en-us")
    sf.write(out, samples, sr)
    return len(samples) / sr

if __name__ == "__main__":
    d = synth(sys.argv[1], sys.argv[2], *(sys.argv[3:4]))
    print(f"wrote {sys.argv[2]} ({d:.1f}s)")

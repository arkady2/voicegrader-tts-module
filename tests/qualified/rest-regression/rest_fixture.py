import hashlib
import io
import wave
from pathlib import Path

import app as service
import uvicorn

audio = Path("/a05/fixture-piper.wav").read_bytes()

with wave.open(io.BytesIO(audio), "rb") as w:
    duration = w.getnframes() / w.getframerate()
    sample_rate = w.getframerate()

def fixture_generate(url, text, *args, **kwargs):
    if url.endswith(":1"):
        raise ConnectionError("A05 injected engine failure")

    return audio, {
        "duration_seconds": duration,
        "audio_duration_seconds": duration,
        "generation_seconds": 0.001,
        "generation_time_seconds": 0.001,
        "sample_rate": sample_rate,
        "rtf": 0.001 / duration,
        "test_fixture": True,
        "fixture_sha256": hashlib.sha256(audio).hexdigest()
    }

service.generate_real_piper = fixture_generate

uvicorn.run(
    service.app,
    host="0.0.0.0",
    port=8000,
    log_level="info"
)

from __future__ import annotations

import hashlib
import io
import json
import os
import tempfile
import time
from pathlib import Path
from threading import Lock
from typing import Any, Dict, Optional

import numpy as np
import soundfile as sf
import torch
from fastapi import FastAPI, HTTPException
from fastapi.responses import Response
from pydantic import BaseModel, Field, model_validator

ENGINE_NAME = os.getenv("ENGINE_NAME", "omnivoice")
ENGINE_DISPLAY_NAME = os.getenv("ENGINE_DISPLAY_NAME", "OmniVoice")
OMNIVOICE_MODEL_ID = os.getenv("OMNIVOICE_MODEL_ID", "k2-fsa/OmniVoice")
OMNIVOICE_DEVICE = os.getenv("OMNIVOICE_DEVICE", "cuda:0")
OMNIVOICE_MODEL_PATH = os.getenv("OMNIVOICE_MODEL_PATH", "").strip()
OMNIVOICE_SPEAKER_WAV = os.getenv("OMNIVOICE_SPEAKER_WAV", "/voices/Arek.wav")
OMNIVOICE_REF_TEXT_FILE = os.getenv("OMNIVOICE_REF_TEXT_FILE", "/voices/Arek.ref.txt")
OMNIVOICE_REF_TEXT = os.getenv("OMNIVOICE_REF_TEXT", "").strip() or None
if not OMNIVOICE_REF_TEXT and Path(OMNIVOICE_REF_TEXT_FILE).is_file():
    OMNIVOICE_REF_TEXT = Path(OMNIVOICE_REF_TEXT_FILE).read_text(encoding="utf-8").strip() or None
OMNIVOICE_PRELOAD_MODEL = os.getenv("OMNIVOICE_PRELOAD_MODEL", "false").lower() in {"1", "true", "yes", "on"}
OMNIVOICE_NUM_STEP = int(os.getenv("OMNIVOICE_NUM_STEP", "32"))
OMNIVOICE_SPEED = float(os.getenv("OMNIVOICE_SPEED", "1.0"))
OMNIVOICE_SAMPLE_RATE = int(os.getenv("OMNIVOICE_SAMPLE_RATE", "24000"))


app = FastAPI(title=f"VoiceMed Real TTS Adapter - {ENGINE_DISPLAY_NAME}", version="0.3.0")





_model = None
_model_loaded_at: Optional[float] = None
_model_lock = Lock()
_infer_lock = Lock()




class DirectGenerateRequest(BaseModel):
    """Endpoint diagnostyczny: zwraca WAV bezpośrednio w odpowiedzi HTTP."""

    text: str = Field(min_length=1, max_length=5000)
    language_id: str | None = "pl"
    ref_audio: str | None = None
    ref_text: str | None = None
    instruct: str | None = None
    num_step: int = Field(default=32, ge=4, le=64)
    speed: float = Field(default=1.0, gt=0.1, le=3.0)

    @model_validator(mode="after")
    def validate_mode(self) -> "DirectGenerateRequest":
        if self.ref_audio and self.instruct:
            raise ValueError("Użyj ref_audio albo instruct, nie obu jednocześnie.")
        return self








def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as file_obj:
        for chunk in iter(lambda: file_obj.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def audio_info(path: Path) -> Dict[str, Any]:
    info = sf.info(str(path))
    return {
        "sample_rate": int(info.samplerate),
        "channels": int(info.channels),
        "frames": int(info.frames),
        "duration_sec": float(info.frames / info.samplerate) if info.samplerate else None,
        "format": "wav",
    }


def load_model():
    global _model, _model_loaded_at

    with _model_lock:
        if _model is not None:
            return _model

        if not torch.cuda.is_available():
            raise RuntimeError(
                "CUDA nie jest dostępna w kontenerze. Sprawdź --gpus all i NVIDIA Container Toolkit."
            )

        from omnivoice import OmniVoice

        started = time.perf_counter()
        model_source = OMNIVOICE_MODEL_PATH or OMNIVOICE_MODEL_ID

        if OMNIVOICE_MODEL_PATH and not Path(model_source).is_dir():
            raise RuntimeError("Configured OmniVoice snapshot does not exist")

        def reject_asr(*args, **kwargs):
            raise RuntimeError("ASR is disabled in TTSCompare")

        OmniVoice.load_asr_model = reject_asr
        OmniVoice.transcribe = reject_asr

        candidate = OmniVoice.from_pretrained(
            model_source,
            device_map=OMNIVOICE_DEVICE,
            dtype=torch.float16,
            load_asr=False,
        )


        torch.cuda.synchronize()

        if candidate._asr_pipe is not None:
            raise RuntimeError("Unexpected ASR initialization")

        _model = candidate
        _model_loaded_at = time.perf_counter() - started
        return _model


def normalize_language(language: str | None) -> str:
    return (language or "pl").strip().lower()




def synthesize_to_file(
    *,
    text: str,
    wav_path: Path,
    language_id: str | None,
    ref_audio: str | None,
    ref_text: str | None,
    instruct: str | None,
    num_step: int,
    speed: float,
) -> tuple[float, Dict[str, Any]]:
    model = load_model()

    kwargs: Dict[str, Any] = {
        "text": text,
        "num_step": num_step,
        "speed": speed,
    }
    if language_id:
        kwargs["language"] = language_id
    if not ref_audio and not instruct:
        ref_audio = OMNIVOICE_SPEAKER_WAV
    reference_sha = None
    voice_used = None
    if ref_audio:
        ref_path = Path(ref_audio)
        if not ref_text and ref_path.resolve() == Path(OMNIVOICE_SPEAKER_WAV).resolve():
            ref_text = OMNIVOICE_REF_TEXT
        if not ref_path.is_file():
            raise FileNotFoundError(f"Nie znaleziono pliku referencyjnego: {ref_audio}")
        kwargs["ref_audio"] = str(ref_path)
        if not isinstance(ref_text, str) or not ref_text.strip():
            raise ValueError("Reference transcript is required; automatic ASR is disabled")
        kwargs["ref_text"] = ref_text.strip()
        reference_sha = sha256_file(ref_path)
        if ref_path.resolve() == Path(OMNIVOICE_SPEAKER_WAV).resolve():
            voice_used = "Arek"
    elif instruct:
        kwargs["instruct"] = instruct

    started = time.perf_counter()
    with _infer_lock:
        torch.cuda.synchronize()
        torch.cuda.reset_peak_memory_stats()
        audio_list = model.generate(**kwargs)
        torch.cuda.synchronize()
        peak_cuda_allocated_mib = torch.cuda.max_memory_allocated() / 1024**2
    elapsed_sec = time.perf_counter() - started

    if reference_sha is not None and reference_sha != sha256_file(ref_path):
        raise RuntimeError("Reference changed during synthesis")

    if not audio_list:
        raise RuntimeError("Model zwrócił pusty wynik audio.")

    waveform = np.asarray(audio_list[0], dtype=np.float32).squeeze()
    if waveform.ndim != 1:
        raise RuntimeError(f"Nieoczekiwany kształt audio: {waveform.shape}")

    sf.write(
        str(wav_path),
        waveform,
        OMNIVOICE_SAMPLE_RATE,
        format="WAV",
        subtype="PCM_16",
    )
    info = audio_info(wav_path)
    info["voice_used"] = voice_used
    info["speaker_wav_sha256"] = reference_sha
    info["ref_text_provided"] = bool(kwargs.get("ref_text"))
    info["peak_cuda_allocated_mib"] = peak_cuda_allocated_mib
    return elapsed_sec, info


@app.on_event("startup")
async def startup() -> None:
    if OMNIVOICE_PRELOAD_MODEL:
        try:
            load_model()
        except Exception as exc:  # noqa: BLE001
            print(f"[WARN] OmniVoice preload failed: {exc}", flush=True)


@app.get("/health")
async def health() -> Dict[str, Any]:
    speaker_path = Path(OMNIVOICE_SPEAKER_WAV)
    return {
        "status": "ok",
        "engine": ENGINE_NAME,
        "display_name": ENGINE_DISPLAY_NAME,
        "model_name": OMNIVOICE_MODEL_ID,
        "model_loaded": _model is not None,
        "model_device": OMNIVOICE_DEVICE,
        "model_load_elapsed_sec": round(_model_loaded_at, 3) if _model_loaded_at else None,
        "cuda_available": torch.cuda.is_available(),
        "gpu_name": torch.cuda.get_device_name(0) if torch.cuda.is_available() else None,
        "speaker_wav": str(speaker_path),
        "speaker_wav_exists": speaker_path.exists(),
        "speaker_wav_size_bytes": speaker_path.stat().st_size if speaker_path.exists() else None,
    }


@app.post("/warmup")
async def warmup() -> Dict[str, Any]:
    try:
        started = time.perf_counter()
        load_model()
        return {
            "status": "ok",
            "engine": ENGINE_NAME,
            "model_loaded": True,
            "model_device": OMNIVOICE_DEVICE,
            "elapsed_sec": round(time.perf_counter() - started, 3),
            "speaker_wav": OMNIVOICE_SPEAKER_WAV,
        }
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(status_code=500, detail=repr(exc)) from exc




@app.post("/generate")
async def generate_direct(req: DirectGenerateRequest) -> Response:
    """Zachowany endpoint diagnostyczny z wersji 0.2.0."""

    started = time.perf_counter()
    try:
        with tempfile.TemporaryDirectory() as tmpdir:
            wav_path = Path(tmpdir) / "output.wav"
            generation_elapsed_sec, info = synthesize_to_file(
                text=req.text,
                wav_path=wav_path,
                language_id=req.language_id,
                ref_audio=req.ref_audio,
                ref_text=req.ref_text,
                instruct=req.instruct,
                num_step=req.num_step,
                speed=req.speed,
            )
            wav_bytes = wav_path.read_bytes()
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(
            status_code=500,
            detail=f"Generacja OmniVoice nie powiodła się: {type(exc).__name__}: {exc}",
        ) from exc

    request_elapsed_sec = time.perf_counter() - started
    headers = {
        "X-Generation-Time-Sec": f"{generation_elapsed_sec:.6f}",
        "X-Request-Time-Sec": f"{request_elapsed_sec:.6f}",
        "X-Audio-Duration-Sec": f"{float(info.get('duration_sec') or 0.0):.6f}",
        "X-Sample-Rate": str(info.get("sample_rate") or OMNIVOICE_SAMPLE_RATE),
        "X-Model": OMNIVOICE_MODEL_ID,
        "X-GPU-Used": "true",
        "X-Peak-CUDA-Allocated-MiB": f"{info['peak_cuda_allocated_mib']:.6f}",
    }
    if info.get("voice_used"):
        headers["X-Voice"] = info["voice_used"]
    if info.get("speaker_wav_sha256"):
        headers["X-Speaker-Wav-SHA256"] = info["speaker_wav_sha256"]
    headers["X-Ref-Text-Provided"] = str(info["ref_text_provided"]).lower()
    return Response(content=wav_bytes, media_type="audio/wav", headers=headers)

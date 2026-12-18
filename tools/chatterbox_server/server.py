#!/usr/bin/env python3
"""Local-only Indonesian Chatterbox TTS bridge for JOKO AI.

No voice cloning or audio prompt is accepted. The model runs on the PC and
returns generated WAV audio to a trusted device on the same local network.
"""
from __future__ import annotations

import io
import os
import secrets
from functools import lru_cache

import torch
import torchaudio
from fastapi import FastAPI, Header, HTTPException
from fastapi.responses import Response
from huggingface_hub import hf_hub_download
from pydantic import BaseModel, Field
from safetensors.torch import load_file
from chatterbox.tts import ChatterboxTTS

MODEL_REPO = "grandhigh/Chatterbox-TTS-Indonesian"
MODEL_REVISION = "15027c1"
CHECKPOINT = "t3_cfg.safetensors"
API_TOKEN = os.environ.get("JOKO_TTS_TOKEN", "")

app = FastAPI(title="JOKO local TTS", version="0.1.0")


class TTSRequest(BaseModel):
    text: str = Field(min_length=1, max_length=900)


@lru_cache(maxsize=1)
def load_model():
    device = "cuda" if torch.cuda.is_available() else "cpu"
    # Match the already-reviewed project smoke-test loading path.
    model = ChatterboxTTS.from_pretrained(device=device)
    checkpoint_path = hf_hub_download(
        repo_id=MODEL_REPO,
        filename=CHECKPOINT,
        revision=MODEL_REVISION,
    )
    model.t3.load_state_dict(load_file(checkpoint_path, device="cpu"))
    return model


@app.get("/health")
def health():
    return {"status": "ok", "model": MODEL_REPO, "revision": MODEL_REVISION}


@app.post("/tts")
def synthesize(payload: TTSRequest, authorization: str | None = Header(default=None)):
    if not API_TOKEN:
        raise HTTPException(status_code=503, detail="Server token is not configured.")
    supplied = authorization.removeprefix("Bearer ").strip() if authorization else ""
    if not secrets.compare_digest(supplied, API_TOKEN):
        raise HTTPException(status_code=401, detail="Unauthorized.")
    text = payload.text.strip()
    if not text:
        raise HTTPException(status_code=400, detail="Text is empty.")
    try:
        model = load_model()
        with torch.inference_mode():
            audio = model.generate(text)
        buffer = io.BytesIO()
        torchaudio.save(buffer, audio.detach().cpu(), model.sr, format="wav")
        return Response(
            content=buffer.getvalue(),
            media_type="audio/wav",
            headers={"Cache-Control": "no-store"},
        )
    except torch.cuda.OutOfMemoryError:
        if torch.cuda.is_available():
            torch.cuda.empty_cache()
        raise HTTPException(status_code=503, detail="GPU kehabisan VRAM; coba tutup aplikasi GPU lain.")
    except Exception as error:
        raise HTTPException(status_code=500, detail=f"TTS generation failed: {type(error).__name__}.")

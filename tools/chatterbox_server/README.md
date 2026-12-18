# JOKO local Chatterbox TTS bridge

This is an experimental PC-hosted TTS bridge for the Android app. It is not
bundled into the APK. The PC and Poco F7 must be on the same trusted Wi-Fi/LAN.

## Safety and scope

- Uses the pinned Indonesian Chatterbox fine-tune revision `15027c1`.
- Accepts text only; it does not accept reference audio or perform voice cloning.
- Requires a bearer token and should only be exposed on a trusted local network.
- Do not port-forward this service to the public internet.
- This is a natural Indonesian TTS candidate, not a verified anime-style voice.
  Listen to generated samples before deciding whether to use it as JOKO-CHAN's voice.
- The first run downloads model files from Hugging Face. Keep generated audio local.

## PC setup

Use Python 3.11 in a dedicated virtual environment. Install a PyTorch and
torchaudio build compatible with the PC's NVIDIA CUDA driver first, then run:

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r tools/chatterbox_server/requirements.txt
```

Set a private token in the current PowerShell session, then start the service:

```powershell
$env:JOKO_TTS_TOKEN = "replace-with-a-long-random-token"
uvicorn tools.chatterbox_server.server:app --host 0.0.0.0 --port 8765
```

The first synthesis loads the model and may take time. Check
`http://127.0.0.1:8765/health` from the PC. Keep Windows Firewall limited to
the private network and port 8765. Do not share the token publicly.

## API

`POST /tts` with header `Authorization: Bearer <token>` and JSON body:

```json
{"text":"Hai! Aku JOKO-CHAN. Senang bertemu denganmu!"}
```

A successful response is `audio/wav`. The Android client integration is a
separate next step after the PC smoke test confirms model loading, Indonesian
pronunciation, latency, and available VRAM. If CUDA runs out of memory, close
GPU-heavy applications or test CPU mode (which may be slow).

## Known limitations

This bridge does not make the model anime-like by itself. The Indonesian
fine-tune is being evaluated for pronunciation and naturalness only. A distinct
expressive anime character voice may require a suitable expressive model or
licensed voice design and a separate listening evaluation.

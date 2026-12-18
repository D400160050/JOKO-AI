# JOKO local Chatterbox TTS bridge

Experimental PC-hosted Indonesian TTS for JOKO AI. The model is not bundled
into the APK. Android and PC must be able to reach each other on a trusted
private network or private VPN.

## Safety

- Pinned Indonesian fine-tune revision: `15027c1`.
- Text-only API; no reference audio or voice cloning.
- Android client requires HTTPS and a bearer token.
- Never port-forward this service to the public internet.
- The model is a natural Indonesian TTS candidate, not a verified anime voice.
- First synthesis downloads model files from Hugging Face.

## PC preparation

Use Python 3.11 in a dedicated virtual environment. Install a PyTorch and
torchaudio build compatible with the NVIDIA driver first:

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r tools/chatterbox_server/requirements.txt
```

## HTTPS setup

The Android client uses the normal Android TLS trust store. Obtain a certificate
for a private hostname that resolves to the PC, with a certificate chain trusted
by Android. A self-signed certificate is normally rejected. Do not disable
certificate validation or use a trust-all certificate manager. A private VPN
with a managed HTTPS hostname is another option.

Set a long random token and run Uvicorn with the certificate and private key:

```powershell
$env:JOKO_TTS_TOKEN = "replace-with-a-long-random-token"
uvicorn tools.chatterbox_server.server:app --host 0.0.0.0 --port 8765 --ssl-certfile "C:\path\to\fullchain.pem" --ssl-keyfile "C:\path\to\private-key.pem"
```

Check `https://YOUR-PRIVATE-HOSTNAME:8765/health` from a device that trusts
the certificate. Restrict Windows Firewall to the private network and port
8765. Never publish the token or private key.

## Android setup

In JOKO AI > Pengaturan:
1. Enable **Gunakan suara neural dari PC (eksperimental)**.
2. Enter the HTTPS base URL, e.g. `https://YOUR-PRIVATE-HOSTNAME:8765`.
3. Enter the same bearer token as `JOKO_TTS_TOKEN`.
4. Save. If the server cannot be reached or audio playback fails, JOKO falls
   back to Android's built-in TTS.

The Android client checks for an HTTPS URL, verifies the WAV content type,
limits downloads to 20 MB, and stores the token encrypted with Android Keystore.
It sends only reply text, never microphone recordings.

## API

`POST /tts`, header `Authorization: Bearer <token>`, JSON body:

```json
{"text":"Hai! Aku JOKO-CHAN. Senang bertemu denganmu!"}
```

Success returns `audio/wav`. The server disables interactive API docs and
rejects generated WAV responses larger than 20 MB. CUDA out-of-memory errors
return a service-unavailable response; CPU fallback may be slow.

## Limitations and test status

The Indonesian fine-tune may sound natural but is not confirmed to sound like
anime. Evaluate pronunciation, expressiveness, latency, and VRAM after running
the PC smoke test. The PC model and end-to-end Android playback have not yet
been tested. Keep the neural option off until a trusted HTTPS endpoint exists.

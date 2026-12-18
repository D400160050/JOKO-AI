# Hai JOKO Android integration audit

Review date: 2026-12-18
Branch: feature/wakeword-foreground-service

## Verified source state

- `WakeWordService` currently instantiates `OpenWakeWordDetector` directly.
- `OpenWakeWordDetector` expects `app/src/main/assets/wakeword/hai_joko.onnx`.
- The service deliberately treats a missing model as an error and stops; it does not claim wake-word readiness.
- `WakeWordDetector.Listener` has an `onListeningStarted()` callback intended to be emitted only after microphone capture is verified.
- The current openWakeWord adapter does not emit that callback. The service therefore stays in STARTING rather than claiming LISTENING.
- A `SherpaOnnxDetector` prototype exists under the separate `sherpaPrototype` source set. It expects encoder/decoder/joiner/tokens assets and performs explicit AudioRecord state checks.
- The app module already declares sherpa-onnx v1.13.3, but the prototype is not the active production source path and is not wired into `WakeWordService`.
- No approved Indonesian model assets are present in the inspected source. No trained Hai JOKO model or device accuracy result is established.

## Integration decision

Do not switch the service to the Sherpa prototype merely because the dependency is present. First select and verify a compatible model family and exact model files. A runtime can load successfully yet still recognize Indonesian poorly.

The next implementation should be a separate, opt-in Sherpa KWS integration behind the existing `WakeWordDetector` interface. It must:
1. Keep model loading separate from microphone startup.
2. Verify all model assets and model configuration before creating the spotter.
3. Verify AudioRecord STATE_INITIALIZED and RECORDSTATE_RECORDING before emitting onListeningStarted.
4. Handle positive, negative, and empty decoder results without false detection.
5. Stop and join the audio worker, then release AudioRecord before speech recognition takes the microphone.
6. Surface read/model errors and stop the foreground service safely.
7. Remain unavailable when model assets are absent; do not ship dummy files or a hard-coded success state.

## Current readiness

| Area | State |
|---|---|
| WAV intake validation | Passed for the user's current pilot folders |
| Indonesian TTS smoke test | Not run |
| Approved Indonesian KWS model | Not selected |
| Model assets in Android app | Not present/approved |
| Sherpa Android prototype | Exists, not wired into service |
| Runtime lifecycle | Partial; service currently uses openWakeWord adapter |
| POCO F7 detection accuracy | Not tested |

## Privacy and release rules

- Do not commit user-recorded WAVs, generated TTS WAVs, or private audio manifests.
- Keep inference on-device.
- Keep listening opt-in and provide persistent notification Pause/Stop controls.
- Do not claim the wake phrase works until held-out tests report false activations/hour, misses, latency, and device resource use.

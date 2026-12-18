# Hai JOKO implementation status

## Verified repository state
- The custom hai_joko.onnx model is not present in Android assets.
- One consented real positive recording from the primary speaker is prepared locally; raw audio is not committed to GitHub.
- Chatterbox Indonesian TTS smoke-test script, pinned revision default, and review-only synthetic manifest builder are present. They have not been executed in the user's PC environment.
- Synthetic TTS candidates remain ungenerated/unreviewed; do not treat them as approved training samples.
- The dataset validator checks WAV format/basic signal quality only; it cannot confirm phrase content, consent, or model accuracy.
- Indonesian negative phrase text prompts are present; they are not audio samples and need review before use.

## Training path
- A custom Indonesian detector is still required. The stock openWakeWord automatic trainer assumes English in parts of its pipeline; use a separately validated Indonesian data/feature path.
- Keep real voice recordings local and private. Use the user's recording as pronunciation reference and held-out evaluation, not as the entire training set.
- Do not use voice cloning or upload the user's voice to third-party services.
- Verify model, training dataset, and generated-data license terms separately before distribution.
- Keep all WAV files and local manifests out of GitHub.

## Android runtime audit
- The shared WakeWordDetector.Listener now has an optional onListeningStarted() callback; the service publishes LISTENING only from this callback.
- The current openWakeWord adapter does not invoke that callback, so it remains in STARTING rather than falsely claiming microphone readiness.
- A sherpa-onnx adapter experiment is isolated under app/src/sherpaPrototype/ and is excluded from the default Android source set. It is not compiled, wired into the service, or validated.
- The sherpa Android AAR, JNI libraries, and an Indonesian KWS model are not present. Do not add an unverified Maven coordinate or enable the prototype before the exact AAR/API and model are confirmed.
- The current Android adapter uses com.github.msnilsen:openwakeword-android:0.1.0.
- Its documented custom classifier tensor contract is input [1,16,96], output [1,1].
- Upstream build() does not load ONNX sessions; they initialize in the worker thread when start() is called.
- Upstream worker catches/logs exceptions without a structured public startup/audio error callback; AudioRecord initialization failure can silently end the worker from the app's perspective.
- stop() joins for up to 3 seconds but does not report confirmed worker termination.
- Therefore current adapter prepare() does not prove detector readiness. Do not display LISTENING based only on prepare() or start() invocation.
- See docs/ANDROID-WAKEWORD-RUNTIME-AUDIT.md for required fork/runtime decision and acceptance tests.

## Acceptance gates before enabling wake-word listening
1. Custom Indonesian "Hai JOKO" model trained and evaluated on held-out real recordings and noisy conditions.
2. False accepts/hour, misses, latency, CPU/memory, and battery impact measured.
3. Runtime reports successful model loading and microphone capture; failures are visible.
4. Microphone use is opt-in, visibly indicated, pausable and stoppable.
5. No raw audio uploaded or retained by the wake-word pipeline.
6. Stop-before-speech-recognition handoff is confirmed.

Do not substitute an English pretrained model or a placeholder model for the custom phrase model.

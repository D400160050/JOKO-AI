# Hai JOKO implementation status

## Verified repository state
- The custom `hai_joko.onnx` model is not yet present in the Android assets.
- One consented positive recording from the primary speaker has been prepared locally in the private dataset workspace; the audio itself is not committed to this repository.
- The local sample is WAV PCM, mono, 16 kHz, 16-bit. It remains a single sample and is not sufficient to train or evaluate a dependable wake-word model.
- The dataset manifest builder creates review candidates only; it does not inspect audio or certify labels.
- The negative manifest unit tests cover target phrase filtering and path traversal.

## Next data-collection milestone
- Collect 30–50 separate positive clips from the primary consenting speaker across multiple short sessions.
- Collect varied negative speech from consenting contributors, without recording private conversations or bystanders.
- Manually listen to every clip, confirm its label and consent, then validate its technical format.
- Keep raw audio and manifests private and local; do not commit them to GitHub.

## Acceptance gates before enabling wake-word listening
1. A custom Indonesian "Hai JOKO" model is trained and evaluated on held-out speakers and noisy conditions.
2. False accepts and false rejects are measured with a documented test set.
3. Android microphone foreground-service lifecycle and runtime errors are observable.
4. Microphone use is opt-in, visibly indicated, and can be paused or stopped.
5. No raw audio is uploaded or retained by the wake-word pipeline.

Do not substitute an English pretrained model or a placeholder model for the custom phrase model.

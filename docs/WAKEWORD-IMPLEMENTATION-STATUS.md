# Hai JOKO implementation status

## Verified repository state
- The custom `hai_joko.onnx` model is not yet present in the Android assets.
- One consented positive recording from the primary speaker has been prepared locally in the private dataset workspace; the audio itself is not committed to this repository.
- The local sample is WAV PCM, mono, 16 kHz, 16-bit. It is a useful seed/reference clip, not enough to train or evaluate a dependable wake-word model.
- The dataset manifest builder creates review candidates only; it does not inspect audio or certify labels.
- The negative manifest unit tests cover target phrase filtering and path traversal.

## Recommended data strategy
- Keep the primary speaker's real recordings local and private. Do not upload voice recordings to a third-party model-training service or commit them to GitHub.
- Use the real recordings as pronunciation references and for held-out evaluation.
- Investigate an offline synthetic-data pipeline with generic Indonesian TTS voices, if the TTS model and generated-audio licenses permit this use. Do not clone the speaker's voice.
- Generate varied positive synthetic examples for the exact phrase "Hai JOKO", then add diverse negative speech/noise examples. The upstream openWakeWord project describes custom training with synthetic positive data and large negative datasets; its included pretrained wake-word models are English-focused, so they are not a drop-in Indonesian solution.
- Upstream custom-model examples recommend at least 20,000 generated positive samples as a starting point; this is a training-pipeline target, not a guarantee of accuracy. See https://github.com/dscripka/openWakeWord and https://github.com/dscripka/openWakeWord/blob/main/examples/custom_model.yml.
- Collect 30–50 separate real positive clips from the primary consenting speaker across multiple sessions for evaluation and pronunciation coverage, not as the entire training corpus.
- Collect varied negative speech from consenting contributors, without recording private conversations or bystanders.
- Manually listen to every real clip, confirm its label and consent, then validate its technical format.
- Keep raw audio and manifests private and local; do not commit them to GitHub.

## Acceptance gates before enabling wake-word listening
1. A custom Indonesian "Hai JOKO" model is trained and evaluated on held-out real recordings and noisy conditions.
2. False accepts and false rejects are measured with a documented test set.
3. Android microphone foreground-service lifecycle and runtime errors are observable.
4. Microphone use is opt-in, visibly indicated, and can be paused or stopped.
5. No raw audio is uploaded or retained by the wake-word pipeline.

Do not substitute an English pretrained model or a placeholder model for the custom phrase model.

# Hai JOKO implementation status

## Verified repository state
- The custom hai_joko.onnx model is not yet present in the Android assets.
- One consented positive recording from the primary speaker has been prepared locally in the private dataset workspace; the audio itself is not committed to this repository.
- The local sample is WAV PCM, mono, 16 kHz, 16-bit. It is a useful seed/reference clip, not enough to train or evaluate a dependable wake-word model.
- The dataset manifest builder creates review candidates only; it does not inspect audio or certify labels.
- The negative manifest unit tests cover target phrase filtering and path traversal.

## Recommended data strategy
- Keep the primary speaker's real recordings local and private. Do not upload voice recordings to a third-party model-training service or commit them to GitHub.
- Use the real recordings as pronunciation references and for held-out evaluation.
- A Piper Indonesian voice (id_ID-news_tts-medium) exists, so a local TTS smoke test is a plausible next experiment. Confirm pronunciation and exact model/output license before using its audio for project training.
- Important limitation: the upstream openWakeWord automatic training pipeline is designed and tested for English; its adversarial negative-text generation assumes English. Do not treat its stock automatic trainer as Indonesian-ready. See docs/INDONESIAN-WAKEWORD-TRAINING-SPIKE.md.
- If the TTS smoke test passes, use a separately validated manual/custom feature-training path for Indonesian positives and properly licensed negative data.
- The upstream sample config recommends at least 20,000 positive synthetic samples as a starting point (often 100,000+ is better); this is a reference training scale, not a guarantee of accuracy.
- Collect 30–50 separate real positive clips from the primary consenting speaker across multiple sessions for pronunciation coverage and held-out evaluation, not as the entire training corpus.
- Manually listen to every real clip, confirm its label and consent, then validate its technical format.
- Keep raw audio and manifests private and local; do not commit them to GitHub.

## Acceptance gates before enabling wake-word listening
1. A custom Indonesian "Hai JOKO" model is trained and evaluated on held-out real recordings and noisy conditions.
2. False accepts and false rejects are measured with a documented test set.
3. Android microphone foreground-service lifecycle and runtime errors are observable.
4. Microphone use is opt-in, visibly indicated, and can be paused or stopped.
5. No raw audio is uploaded or retained by the wake-word pipeline.

Do not substitute an English pretrained model or a placeholder model for the custom phrase model.

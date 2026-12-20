# Hai JOKO implementation status

## Verified repository state
- The custom `hai_joko.onnx` model is not yet present in the Android assets.
- The dataset manifest builder creates review candidates only; it does not inspect audio or certify labels.
- The negative manifest unit tests cover target phrase filtering and path traversal.

## Acceptance gates before enabling wake-word listening
1. A custom Indonesian "Hai JOKO" model is trained and evaluated on held-out speakers and noisy conditions.
2. False accepts and false rejects are measured with a documented test set.
3. Android microphone foreground-service lifecycle and runtime errors are observable.
4. Microphone use is opt-in, visibly indicated, and can be paused or stopped.
5. No raw audio is uploaded or retained by the wake-word pipeline.

Do not substitute an English pretrained model or a placeholder model for the custom phrase model.

# Hai JOKO — next implementation plan

Status: research plan only. This commit does not add a model, change Android runtime code, or authorize an APK build.

## Decision after checking current KWS options

- Do not select the currently published Sherpa-ONNX KWS checkpoints for Indonesian. The official KWS model list currently names Chinese and English models; Android APK examples likewise identify zh and en model variants.
- Keep Sherpa-ONNX as a possible runtime/integration option only if a separately trained Indonesian-compatible model is produced and its input contract is verified.
- Preferred training experiment: Google's `kws_streaming` pipeline. Its documented path supports custom labeled WAV data, streaming conversion, TFLite export, and phone inference. This is a training route, not a ready-made Indonesian "Hai JOKO" model.

## Proposed experiment

Train a single phrase-level target, `hai_joko`, rather than independently detecting `hai` and `joko`. Separate word detectors plus a timing state machine are likely to introduce boundary and false-trigger problems and should remain a fallback experiment only.

### Dataset contract

- Input: mono PCM WAV, 16 kHz, consistent one-second training windows for the initial KWS experiment.
- Classes: `hai_joko` (positive phrase), `unknown` (ordinary Indonesian speech and confusing phrases), and `silence/background` (room noise and non-speech).
- Include varied speakers, speaking rates, distances, microphone orientations, and quiet/noisy environments, with consent.
- Split by speaker and recording session before training. Do not place clips from one speaker/session across train and test.
- Keep the user's existing 20 positive and 20 negative clips on the user's device. They are a pilot set only; they are not enough to establish generalization or reliable false-accept rates.
- Do not upload the user's recordings to GitHub, Colab, cloud storage, or third-party training services.

### Training and evaluation gates

1. Inspect the exact `kws_streaming` revision, dependencies, model recipe, and license before running.
2. Build a local-only dataset preparation/validation script. It must check WAV encoding, sample rate, duration, channel count, clipping, and labels without uploading audio.
3. Collect a sufficiently varied, consented dataset. Keep a speaker/session manifest locally and exclude it from Git.
4. Train a baseline phrase model with train/validation/test splits grouped by speaker/session.
5. Report test-set precision/recall, missed detections, false accepts per hour on continuous negative recordings, trigger latency, and per-speaker results. Do not approve a model from accuracy alone.
6. Convert the selected checkpoint to streaming TFLite and verify tensor shape, sample rate, frame hop, state handling, and quantization against the training pipeline.
7. Benchmark on POCO F7: CPU, RAM, latency, battery, screen-off operation, and microphone lifecycle.
8. Only after all gates pass, wire the actual model into the Android foreground service and request a separate APK build.

## Android integration requirements

- Never create a placeholder `hai_joko.onnx` or report LISTENING before model load and audio capture have actually succeeded.
- Keep the current fail-closed behavior until a real model is packaged.
- Add explicit states for permission denied, model missing, model load failed, microphone initialization failed, listening, detected, and stopped.
- Ensure microphone ownership is released on stop/error and foreground-service notification state matches the actual detector state.
- Test on the target POCO F7 with screen on/off and after app UI closure.

## Privacy and build safety

- User audio remains local/private unless the user explicitly changes that instruction.
- Keep this work on `research/indonesian-hai-joko-kws`. Android builds are triggered by changes on `feature/wakeword-foreground-service`; do not merge or push model/runtime changes there until the model passes validation and the user separately approves an APK build.

## References checked

- Sherpa-ONNX KWS overview and current pretrained model list: https://k2-fsa.github.io/sherpa/onnx/kws/
- Sherpa-ONNX KWS Android APK/model language labels: https://k2-fsa.github.io/sherpa/onnx/kws/apk.html
- Google Research streaming KWS workflow and custom-data training notes: https://github.com/google-research/google-research/tree/master/kws_streaming

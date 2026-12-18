# Indonesian wake-word training spike — Hai JOKO

Status: research finding / implementation gate
Target phrase: Indonesian "Hai JOKO"
Target runtime: existing Android openWakeWord adapter, pending runtime validation

## Findings

1. The upstream openWakeWord automatic training pipeline is not a ready-made Indonesian pipeline. The project maintainer stated that Piper itself can support other languages, but the training code was designed and tested for English; adversarial negative-text generation also assumes English. See https://github.com/dscripka/openWakeWord/issues/181.
2. The upstream sample config is built around Piper sample generation, English phonetic/adversarial generation, background audio and room impulse response augmentation. It recommends at least 20,000 positive generated samples as a starting point, often 100,000+ for better results. This is a reference target, not an accuracy guarantee. See https://github.com/dscripka/openWakeWord/blob/main/examples/custom_model.yml.
3. Piper's voice catalog now includes an Indonesian id_ID-news_tts-medium voice. Its model card lists Indonesian phonemes and a 22,050 Hz sample rate. This establishes that an Indonesian Piper voice exists; it does not establish that the complete openWakeWord automatic training pipeline supports Indonesian. See https://huggingface.co/rhasspy/piper-voices/tree/main/id/id_ID/news_tts/medium.
4. The upstream openWakeWord README says the supplied pretrained wake-word models are English-focused. Do not use one of them as the Hai JOKO detector. See https://github.com/dscripka/openWakeWord.

## Recommended experiment

- Keep the user's real "Hai JOKO" recording private and local. It is a pronunciation reference and later real-world evaluation sample, not a sufficient training set by itself.
- First run a tiny local Piper Indonesian TTS smoke test that generates a few WAVs for the exact phrase "Hai JOKO". Inspect the spoken pronunciation manually; reject samples that sound unnatural or pronounce JOKO incorrectly.
- Confirm the exact voice model card, model-file provenance, and license before using generated audio beyond a private technical experiment. Do not upload the user's voice to TTS or voice-cloning services.
- Do not invoke the stock openWakeWord automated trainer as if it were Indonesian-ready. If the Indonesian TTS smoke test passes, build a controlled manual/custom data path: generate positive WAVs with Indonesian TTS; assemble diverse negative speech/noise data with clear licensing; compute openWakeWord-compatible features; train the binary classifier; export ONNX; and verify the Android tensor contract.
- Keep real user recordings in a held-out evaluation split where possible. Measure false activations per hour, missed detections, latency and device resource use on POCO F7.
- Do not commit voice WAVs, generated audio, or private manifests to GitHub.

## Go / no-go checks

1. Can the selected Indonesian TTS voice pronounce "Hai JOKO" naturally and consistently?
2. Is its model and output use licensed for this project's intended distribution?
3. Can the training feature pipeline be run with Indonesian synthetic positives without relying on English-only adversarial text generation?
4. Does the exported classifier match the Android runtime input [1,16,96] and output [1,1]?
5. Does the Android port load the model and surface microphone/model failures reliably?

Until all checks pass, keep wake-word mode unavailable and do not create a placeholder hai_joko.onnx.

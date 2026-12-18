# Hai JOKO — Indonesian TTS smoke-test gate

Status: preparation only. No wake-word model is trained or approved by this document.

## Why this step exists

The project needs positive examples of the exact Indonesian phrase "Hai JOKO" for a controlled training experiment. The Piper voice catalog includes an Indonesian `id_ID-news_tts-medium` voice. Its published config specifies 22,050 Hz audio and Indonesian eSpeak phonemes. This establishes a candidate TTS source, not that its pronunciation of the project phrase is acceptable.

References:
- Piper Indonesian voice files and config: https://huggingface.co/rhasspy/piper-voices/tree/main/id/id_ID/news_tts/medium
- Voice config: https://huggingface.co/rhasspy/piper-voices/blob/main/id/id_ID/news_tts/medium/id_ID-news_tts-medium.onnx.json
- Voice model card and dataset information: https://huggingface.co/rhasspy/piper-checkpoints/blob/main/id/id_ID/news_tts/medium/MODEL_CARD
- openWakeWord custom model configuration: https://github.com/dscripka/openWakeWord/blob/main/examples/custom_model.yml

## Required smoke test

1. Obtain the exact model and its matching JSON config from the upstream project, keeping their provenance and checksums.
2. Run a local-only TTS test for the exact text `Hai JOKO` and a small set of spelling/capitalization variants only if they produce the same intended spoken phrase.
3. Listen to each generated clip locally. Reject clips with unnatural Indonesian pronunciation, incorrect stress, clipped onset/ending, or an incorrect reading of "JOKO".
4. Record the source model revision, license files, config, generated sample count, sample rate, and checksum in a private experiment log. Do not commit generated audio or user recordings.
5. Resample accepted TTS output to the training pipeline's required 16 kHz mono PCM format only after confirming the pronunciation. Keep the original 22,050 Hz output as the source.
6. Do not treat repeated variants from one TTS voice as a substitute for real consenting speakers or varied acoustic conditions.

## Licensing gate

The Piper voice repository is marked MIT, while the linked voice model card references a training dataset with a CC BY-NC-SA 4.0 license. These are different materials and their permitted uses must not be conflated. Before using generated samples in a distributed or commercial product, review the exact model, dataset, and software terms and obtain appropriate review/approval. If rights are unclear, stop at a private technical smoke test and do not redistribute model files or generated samples.

## Training readiness gate

- The stock openWakeWord automated training pipeline is not considered Indonesian-ready by this project. Its sample configuration recommends at least 20,000 generated positive samples as a starting point, often 100,000 or more; this is not an accuracy guarantee.
- Do not run its English-oriented text/adversarial generation as if it were Indonesian support.
- Keep the user's own WAVs local and use them only as a held-out evaluation set where practical. Do not upload them to GitHub or third-party services.
- A model must not be integrated until the feature extractor, tensor dimensions, classifier output, Android runtime contract, provenance, license, and held-out evaluation have all been verified.
- Report false activations per hour, missed detections, latency, and POCO F7 resource/battery behavior. A format-validation PASS is not a model-accuracy result.

## Current project status

The app-side validator has passed the user's current positive and negative WAV folders. This confirms basic file-format/signal checks only. It does not verify the spoken labels, TTS pronunciation, model training, or detector accuracy. The current dataset remains a pilot set, not a production training corpus.

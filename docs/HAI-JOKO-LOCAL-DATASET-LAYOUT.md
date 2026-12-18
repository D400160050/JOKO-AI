# Hai JOKO local dataset layout (no audio upload)

This guide is for preparing a private local training dataset for the `kws_streaming` experiment. It does not train a model and does not authorize an APK build.

## Important finding from the training code

The `kws_streaming` input pipeline can read user-prepared split folders. With split-data mode enabled, it expects:

- `data_dir/training/<label>/*.wav`
- `data_dir/validation/<label>/*.wav`
- `data_dir/testing/<label>/*.wav`
- `data_dir/<split>/_background_noise_/*.wav`

The folder name is interpreted as the class label. A folder named `hai_joko` is therefore one positive phrase class. Ordinary speech should be placed in a separate `unknown` class/folders according to the experiment's label configuration; non-speech ambient recordings belong in `_background_noise_`.

The parser's default sample rate and clip duration are configurable. The actual recipe must set these consistently with preprocessing and model input. The initial target is mono 16 kHz audio, but do not assume all source WAVs already meet that requirement merely because a previous format check passed.

## Proposed private directory structure

Prepare this on the user's own PC or device storage, not inside Git:

```text
hai_joko_dataset/
  training/
    hai_joko/
    unknown/
    _background_noise_/
  validation/
    hai_joko/
    unknown/
    _background_noise_/
  testing/
    hai_joko/
    unknown/
    _background_noise_/
```

## Split rules

- Split by speaker and recording session, not by randomly scattering clips. A speaker/session used for training must not also appear in validation or testing.
- Testing speakers must be held out until model selection is complete.
- Include multiple consenting speakers, natural Indonesian pronunciation, different speaking rates, distances, and quiet/noisy conditions.
- Unknown examples should be ordinary Indonesian conversation, including phrases that sound somewhat similar to "Hai JOKO", not only silence.
- Background recordings should represent realistic environments without intelligible target phrases.
- Keep a private manifest mapping each file to label, speaker ID, session ID, and environment. Do not commit the manifest or audio to Git.
- The existing 20 positive and 20 negative clips are a pilot set. If all positive clips come from one speaker, they cannot demonstrate speaker-independent performance.

## Evaluation

Do not use training accuracy as the acceptance criterion. Evaluate on held-out continuous recordings and report:
- target phrase recall / missed detections;
- false accepts per hour on ordinary speech and background audio;
- trigger latency;
- per-speaker and per-environment results;
- CPU, RAM, battery, and screen-off behavior on POCO F7.

## Privacy

All audio preparation and training should run locally unless the user explicitly authorizes a different data destination. Never commit WAV files, spectrograms, speaker manifests, or derived embeddings to this repository.

## Source-code references inspected

- Input pipeline: https://github.com/google-research/google-research/blob/master/kws_streaming/data/input_data.py
- Training flags, including split-data, wanted words, sample rate and clip duration: https://github.com/google-research/google-research/blob/master/kws_streaming/train/base_parser.py
- Training loop: https://github.com/google-research/google-research/blob/master/kws_streaming/train/train.py
- Streaming inference and TFLite inference: https://github.com/google-research/google-research/blob/master/kws_streaming/train/inference.py

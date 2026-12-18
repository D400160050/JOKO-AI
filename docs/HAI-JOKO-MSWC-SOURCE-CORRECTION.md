# Hai JOKO — correction: do not infer target coverage from the small MSWC mirror

Review date: 2026-12-18

## New finding

A public Hugging Face mirror, `confit/mswc-parquet`, exposes three configurations: English, "indian", and Spanish. Its "indian" configuration lists only 14 keyword labels:
`tuhan, asia, tahan, teman, rumahnya, kuat, raja, selama, selatan, selamat, pulau, anak, dan, agustus`.

Neither `hai` nor `joko` appears in that mirror's listed labels.

This mirror is not the canonical Indonesian `ind` source and its "indian" config name must not be confused with Indonesian. The label list is not evidence about the complete canonical MSWC Indonesian source.

Source: https://huggingface.co/datasets/confit/mswc-parquet

## Canonical source remains distinct

SEACrowd's dataset loader maps ISO-639-3 `ind` to MLCommons language code `id`, and constructs canonical source Parquet URLs for `id_wav` train/validation/test. That is the correct metadata source to inspect for Indonesian. The public loader schema contains `keyword`, `speaker_id`, `is_valid`, and audio fields.

Source: https://huggingface.co/datasets/SEACrowd/mswc/blob/main/mswc.py

## Corrected status

- Indonesian is listed in the canonical SEACrowd MSWC loader: verified.
- The small `confit/mswc-parquet` mirror includes the exact labels `hai` and `joko`: no, not in its displayed 14-label "indian" config.
- Exact `hai` / `joko` counts in canonical `id_wav` source: still unknown.
- The earlier estimate of Indonesian audio duration must not be used as evidence of target-word availability.
- No wake-word model has been trained.

## Next action

Run the metadata-only audit against canonical `id_wav` Parquet shards (train, validation, test), not the small "indian" mirror. The audit must report exact word counts and speaker diversity. Keep audio bytes unread and never upload the user's personal recordings.

Until those canonical counts are available, do not select a training strategy or claim the dataset contains the two target words.

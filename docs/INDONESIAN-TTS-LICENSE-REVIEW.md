# Indonesian Piper voice — license review gate

Status: unresolved; do not bundle or use for distributed training until reviewed
Voice candidate: id_ID-news_tts-medium

## What the public metadata currently says

- The Hugging Face piper-voices directory page labels the repository/collection MIT and lists the Indonesian ONNX voice files.
- A Piper checkpoint model card for the Indonesian news_tts medium voice identifies the source dataset as data_indsp_news_tts and links CC BY-NC-SA 4.0.
- These are not necessarily the same license grant. A repository-level MIT label does not automatically replace or override rights and conditions attached to the source recordings, training data, or model weights.
- Another current voice listing/model-card view may show a different or revised source-data pointer. Treat this metadata discrepancy as unresolved, not as permission.

## Project decision

Do not use this voice as a bundled app dependency or as a production training-data source yet. It may be considered for a strictly local pronunciation smoke test only after the project owner reviews the model card and source dataset terms. Do not distribute generated WAVs or include this voice model in an APK until the rights are clear.

## Required evidence before approval

1. Pin the exact model repository revision and download checksums.
2. Save the exact model card and source dataset card used for that revision.
3. Determine whether the model weights are licensed separately from the training dataset and whether the rights holder grants that license.
4. Determine whether generated speech may be used to train and distribute a commercial wake-word detector.
5. Record attribution and any share-alike/non-commercial obligations if applicable.
6. If terms remain ambiguous, choose another voice/data source with clear commercial-use permission or obtain permission from the rights holder.

## References checked

- Voice files and repository-level license label: https://huggingface.co/rhasspy/piper-voices/tree/main/id/id_ID/news_tts/medium
- Indonesian voice checkpoint model card and linked dataset license: https://huggingface.co/datasets/rhasspy/piper-checkpoints/blob/main/id/id_ID/news_tts/medium/MODEL_CARD
- Linked source dataset: https://github.com/s-sakti/data_indsp_news_tts
- Piper usage documentation: https://github.com/rhasspy/piper

This document is a technical due-diligence note, not legal advice.

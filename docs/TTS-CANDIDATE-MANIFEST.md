# Synthetic TTS candidate manifest

After running the Chatterbox pronunciation smoke test, this helper can create a local CSV inventory of the resulting WAV files.

## Run

```bash
python tools/build_tts_candidate_manifest.py ./hai-joko-chatterbox-smoke-test --out ./tts_candidates_review.csv
```

Optional metadata:

```bash
python tools/build_tts_candidate_manifest.py ./hai-joko-chatterbox-smoke-test --phrase "Hai JOKO." --model grandhigh/Chatterbox-TTS-Indonesian --revision 15027c1
```

## Important

- The helper does not listen to or transcribe audio.
- Every row is marked `positive_candidate`, `manual_listening_required`, and `split=pending`.
- Listen to each WAV and confirm that it really contains only the intended phrase.
- Do not mix punctuation variants with incorrect pronunciation into the positive set.
- Keep generated audio and CSV output local; do not commit private or unreviewed audio data.
- This is only an inventory. It does not create training features, train a detector, or export ONNX.

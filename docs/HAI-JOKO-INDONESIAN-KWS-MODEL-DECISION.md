# Hai JOKO — model availability decision (Indonesian)

Review date: 2026-12-18
Repository branch: feature/wakeword-foreground-service

## Decision

Do not integrate any currently listed Sherpa-ONNX pretrained KWS model as the Hai JOKO detector.

The official Sherpa-ONNX KWS model list currently documents:
- Zipformer Chinese & English (2025-12-20)
- Zipformer Wenetspeech (Chinese)
- Zipformer GigaSpeech (English)

The official K2-FSA model page likewise describes its two basic pretrained KWS families as Chinese and English. No Indonesian pretrained KWS model is listed in these sources.

This is a language-coverage blocker, not an Android-runtime blocker. Sherpa-ONNX supports Android and open-vocabulary keyword lists, but "open vocabulary" means the decoder can accept a custom keyword string; it does not mean the acoustic model understands every language or pronunciation.

## What this means for "Hai JOKO"

- Do not load the English GigaSpeech model and assume it will recognize Indonesian "Hai JOKO".
- Do not load the Chinese Wenetspeech model.
- Do not treat changing the keyword text to "hai joko" as language adaptation or model training.
- Do not bundle these models as a temporary production solution.
- A successful ONNX load or non-empty decoder result is not proof of Indonesian accuracy.

## Candidate paths still open

### A. Fine-tune a supported KWS base model
Only proceed if the upstream training recipe, tokenizer/phoneme units, training data rights, and adaptation method are verified to support Indonesian. The current public KWS model documentation does not establish that this is a turnkey Indonesian fine-tuning path. Treat this as a research task, not an implementation promise.

### B. Train a dedicated Indonesian phrase detector
Requires a reproducible training environment, substantially more varied consenting speech than the current 20 positive / 20 negative pilot clips, speaker/session-separated evaluation, and a model export compatible with the Android runtime. The current phone-side validator does not train models.

### C. Evaluate Indonesian streaming ASR as a separate architecture
This may allow phrase matching over recognized text, but it is not equivalent to low-power KWS. It must be evaluated for continuous-microphone battery use, latency, false triggers, privacy, and model size before consideration. Do not silently substitute ASR for KWS.

## Required evidence before implementation

1. Exact model URL, revision, checksum, license, and model card.
2. Documented language coverage and tokenizer/phoneme inventory.
3. Offline test of "Hai JOKO" recordings from held-out speakers.
4. Negative tests with ordinary Indonesian speech and similar-sounding phrases.
5. False activations/hour, miss rate, latency, CPU, RAM, and battery measurements on POCO F7.
6. Verified Android tensor/sample-rate contract and complete lifecycle tests.
7. No raw user audio committed to GitHub or sent to a third-party service.

## Current project status

| Item | Status |
|---|---|
| Positive/negative WAV format validation | Passed for current pilot folders |
| Pilot data sufficiency | Not sufficient for a reliable production claim |
| Sherpa Android runtime | Dependency exists; prototype source exists |
| Sherpa pretrained KWS Indonesian model | Not found in official published KWS list |
| Hai JOKO model training | Not started |
| Detector integration | Blocked pending a language-appropriate model |
| POCO F7 accuracy/battery test | Not run |

## Sources

- Sherpa-ONNX official KWS documentation and current pretrained model list: https://k2-fsa.github.io/sherpa/onnx/kws/index.html
- Official K2-FSA pretrained KWS model overview: https://www.k2-fsa.org/models/kws/
- Sherpa-ONNX Android KWS APK/model language notes: https://k2-fsa.github.io/sherpa/onnx/kws/apk.html
- Sherpa-ONNX open-vocabulary KWS explanation: https://github.com/k2-fsa/sherpa/blob/master/docs/source/onnx/kws/index.rst

## Next action

Keep the app's detector fail-closed and make the next development milestone a reproducible model feasibility experiment. Do not change the production service to the prototype until an Indonesian-capable model passes the evidence gates above.

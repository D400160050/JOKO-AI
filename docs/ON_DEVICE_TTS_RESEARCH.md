# JOKO AI — On-device Chatterbox feasibility

Status: research / integration gate. No Android runtime claim is made yet.

## Goal
Run neural Indonesian text-to-speech locally on the POCO F7, without a PC, network connection, or per-request API fee. Keep Android TTS as a reliable fallback. Do not remove the existing optional PC TTS path until the on-device path passes device tests.

## Candidate
Community projects:
- acul3/chatterbox-tts-android: Android app using ExecuTorch; README claims 23 languages, including Indonesian, and a first-run model download of about 2.6 GB.
- acul3/chatterbox-executorch: exports the multilingual Chatterbox pipeline to nine ExecuTorch .pte modules.

These are community integrations, not an official POCO F7 compatibility guarantee. The Android app README's module list and the export repository's module list are not identical; do not mix assets or Kotlin wrappers between revisions without matching every model input/output contract.

## Important compatibility gates
1. Runtime version: The current JOKO app/build.gradle does not declare an ExecuTorch Android dependency. The candidate integration docs show ExecuTorch 1.1.0. A model exported for a different ExecuTorch version may fail to load. Add and pin a runtime only after matching the exact model export revision and its Android wrapper.
2. Model assets: The candidate requires roughly 2.6 GB of model data plus tokenizer and conditioning assets. Keep models as separately downloaded files, not inside the APK. Verify checksums, available storage, interrupted-download recovery, and model-version metadata.
3. Hardware/performance: ExecuTorch can run on CPU and supports hardware delegates, but this does not prove the candidate model uses the POCO F7's NPU. Begin with CPU/XNNPACK compatibility and benchmark cold start, warm synthesis latency, peak memory, heat, and battery. Investigate Qualcomm QNN only after a working CPU baseline and device-specific delegate support are confirmed.
4. Language/voice quality: The community README lists Indonesian; quality and pronunciation must be listened to on the target device. The desired cute, cheerful anime-inspired character voice is a target, not a verified result.
5. Offline behavior: Model download requires internet once. After all assets are downloaded and verified, inference should be tested in airplane mode. Gemini conversation still requires internet; offline TTS only reads text already available locally.
6. Licensing: The upstream Chatterbox model card identifies MIT licensing. Preserve the upstream notices for redistributed code/weights and review the exact license of any community conversion and voice-conditioning samples separately. Do not bundle demo/reference recordings without confirmed rights.

## Indonesian Chatterbox fine-tune follow-up (18 Dec 2026)

A separate Hugging Face repository, grandhigh/Chatterbox-TTS-Indonesian, describes an Indonesian fine-tune and publishes example audio plus model files. Its repository is about 5.32 GB in the visible file listing, including separate multi-gigabyte safetensors. This is not the same artifact format or packaging as acul3's nine-module ExecuTorch export. Do not attempt to load those safetensors through the Android .pte wrapper, or assume the fine-tune has already been exported to the exact Android module signatures.

The model card describes broad Indonesian TTS use, including article/news reading and assistants; it does not establish a cute anime-character voice. The actual example audio must be auditioned before choosing it. If its default speaker identity is not suitable, any voice-conditioning reference must be an original recording made for JOKO or used with the speaker's explicit permission. Do not imitate a real person's or named fictional character's identifiable voice.

The upstream Chatterbox repository is reported as retired research as of August 2026. Treat it as an archived research dependency: pin exact revisions, preserve licenses, and do not assume upstream maintenance or support.

Decision: Indonesian fine-tune is a language-quality candidate, not an approved JOKO-CHAN voice. First audition its published examples and establish the desired original feminine character voice; only then investigate a compatible mobile export. The 2.6 GB multilingual .pte export remains a separate candidate and must not be mixed with the fine-tune's safetensors.

## Smaller Indonesian candidate review (18 Dec 2026)

### Piper Indonesian Q8
A quantized Indonesian Piper ONNX voice is listed at about 15.75 MiB for the acoustic model, with a separate config and an eSpeak NG phonemizer requirement. The voice is described as an Indonesian news-reading voice, not a cute conversational anime character. A separate Piper catalog lists an Indonesian female news voice, but the exact downloadable artifact, voice license, phonemizer integration, and Android runtime still need verification. This is a lightweight pronunciation/latency research candidate, not an approved JOKO-CHAN voice.

### Kokoro / KittenTTS nano
Google's Android streaming sample reports KittenTTS nano at about 32 MB FP16 and a Pixel 8a CPU/XNNPACK time-to-first-audio around 370 ms. This is a useful small-model Android reference, but the sample's documented voices/locales do not establish Indonesian support. Kokoro's published locale list likewise does not include Indonesian in the referenced MediaPipe model catalog. Do not choose it for Indonesian output based on size alone.

### Decision for JOKO
Keep the 2.6 GB Chatterbox route as a high-quality-language candidate, and Piper as a small Indonesian baseline for comparison. Do not replace the desired anime voice with a newsreader voice just to reduce storage. First compare actual Indonesian audio samples, voice style, licensing, and Android feasibility. Model files remain optional separate downloads, never embedded in the base APK.

## Safe integration sequence
- Keep the existing Android TTS and PC neural TTS paths intact.
- Add an isolated OnDeviceTtsEngine interface and model manager only after selecting a pinned, internally consistent model/runtime release.
- Download models over HTTPS to app-private storage with progress, pause/retry, disk-space checks, checksum verification, and a clear delete-model action.
- Load modules off the main thread; serialize inference to avoid memory spikes; stop playback and release native modules on lifecycle shutdown.
- Add a user-visible 'Offline voice model ready' status only after all required assets load successfully.
- Fall back to Android TTS on missing assets, unsupported runtime, out-of-memory, or inference errors.
- Run CI build tests first, then install and benchmark on the actual POCO F7. Never claim offline capability before airplane-mode playback succeeds.

## Current JOKO project facts
- Existing Android wake-word dependency: com.github.msnilsen:openwakeword-android:0.1.0. No ExecuTorch Android dependency is currently declared.
- Existing PC-hosted neural TTS client is optional and HTTPS-only.
- Existing Android TTS is the current dependable fallback.
- No Chatterbox .pte model or ExecuTorch Android runtime is currently integrated into JOKO.
- No on-device Chatterbox inference has been run on the POCO F7 yet.

## Acceptance criteria
- Model download and integrity check complete.
- All modules load on the POCO F7 without crash.
- Indonesian sample phrases synthesize and play in airplane mode.
- No API/network call is made during synthesis.
- Measured latency, memory use, and thermal behavior are acceptable.
- Android TTS fallback still works when the model is unavailable.

## Additional Android runtime candidate review (18 Dec 2026)

### HayaiTTS / sherpa-onnx
The HayaiTTS Android project documents a Kotlin Android TTS service built on sherpa-onnx, with downloadable voice bundles, per-voice SHA-256 verification, offline synthesis, and audition clips. It lists voice families including Piper, Kokoro, Matcha, Supertonic, ZipVoice, and Pocket. It also documents reference-audio cloning for supported ZipVoice/Pocket bundles, requiring mono reference audio plus the exact reference transcript. This is a useful implementation reference for a future JOKO runtime adapter, not a drop-in dependency or proof that its current catalog contains a suitable Indonesian voice.

Important gates before adoption:
- Inspect the live model catalog for an Indonesian voice, exact model family, speaker sample, bundle size, and license.
- Verify the specific bundle supports Indonesian synthesis; language tags on a generic multilingual catalog are not enough.
- For reference-audio cloning, confirm the speaker has authorized that use and supply an accurate transcript. The TikTok clip remains a broad style reference until those rights and transcript are established.
- Check the GPL-3.0 license implications before copying or linking sherpa-onnx runtime code into JOKO. Individual voice licenses vary.
- Build an isolated adapter only after the selected model bundle and API version are pinned.

### Other candidates checked
- Marmalade TTS / Pocket TTS: its current published language list is English, German, French, Spanish, Portuguese, Italian, Dutch, and Japanese; Indonesian is not listed, so it is not selected for JOKO's Indonesian output.
- Google AI Edge Gallery's November 2026 announcement describes expressive on-device TTS and compact speech bundles, but the cited announcement does not establish an Indonesian voice in the exact Android API/model package required by JOKO. Keep it as research only.
- Supertonic Android community app claims multilingual support and offline operation, but a standalone app's claims do not prove an embeddable, license-compatible runtime/model bundle for JOKO. Do not integrate it without checking upstream model languages, API, and licenses.

Decision: HayaiTTS/sherpa-onnx is the strongest Android implementation reference found so far because it documents an actual Android runtime, voice catalog, checksums, and reference-audio workflow. It is not yet an approved JOKO voice engine. Continue with catalog-level Indonesian verification and exact sample audition before changing app dependencies.

## HayaiTTS catalog verification (18 Dec 2026)
The live HayaiTTS model catalog was inspected. The Indonesian entries found are Piper News_tts variants (id-ID / id), listed at approximately 21–67 MB depending on quantization. The catalog labels the voice as a news-style voice; this is useful as an Indonesian pronunciation/latency baseline, but it does not meet JOKO-CHAN's expressive anime-inspired voice requirement. Do not select it as the default character voice.

The catalog's currently documented reference-audio cloning examples are ZipVoice Chinese/English Emilia and Pocket TTS bundles; the available catalog documentation does not establish an Indonesian-capable cloning bundle. Therefore, the TikTok audio cannot yet be used as a verified Indonesian cloning input through this route.

HayaiTTS is a standalone system TTS application, not a ready-made library/API for embedding into JOKO. Its README describes a sherpa-onnx AAR and GPL-3.0 project license, while individual voice and dataset licenses vary. Reusing its runtime would require a separate license review and a deliberate integration, not copying its app wholesale.

Decision: do not add HayaiTTS or the News_tts voice to JOKO as the character engine. Keep it as a baseline only. Continue investigating an Indonesian-capable, mobile-compatible expressive model with a clear license and a supported Android runtime. No dependency or APK behavior changed in this research step.


## Supertonic 3 verification (18 Dec 2026)

The official Supertone/Supertonic-3 model card lists Indonesian (id) among 31 supported languages. It describes an ONNX, local-inference model with about 99 million parameters, fixed preset voice styles, and expression tags such as laugh, breath, and sigh. This makes it a materially stronger Indonesian/offline candidate than the earlier Supertonic 2-era community app evidence.

Important qualifications:
- The public model is fixed-voice; the official open-weight package does not include a local zero-shot voice-cloning pipeline. Voice Builder had provided custom style JSON, but the official service announcement says Voice Builder ended in August 2026, so it is not a dependable new path for creating JOKO's custom voice.
- The model weights are licensed under OpenRAIL-M, while sample code is MIT. Review the actual model license terms before redistribution or commercial use; do not label the model simply MIT.
- The upstream open-source repository was archived in September 2026. It remains available as reference but no longer receives official updates, bug fixes, or support.
- A community Android wrapper's claims of 10 voices and Indonesian support are not proof of an official JOKO-ready runtime or of the intended anime-like voice quality.
- No actual POCO F7 benchmark, Indonesian sample audition, or Android integration has been performed.

Decision: promote Supertonic 3 to the first small-model candidate for a controlled voice-quality and runtime feasibility test, but do not integrate it into the production app yet. Next verify the exact ONNX asset inventory, Android Java/Kotlin inference path, and model license; then compare its Indonesian output against the fixed 14-phrase JOKO evaluation pack. Keep Android TTS as fallback. No app dependency, code, or APK behavior changed in this research step.


## Android Supertonic 3 implementation path (18 Dec 2026)

A concrete Kotlin Android implementation was inspected in the public `chukfinley/supertonic-tts` repository. It uses `com.github.k2-fsa:sherpa-onnx:v1.13.3`, `OfflineTts` with `OfflineTtsSupertonicModelConfig`, CPU provider, Indonesian language code `id`, and selectable speaker IDs. Its README claims 10 presets (M1–M5 and F1–F5) and an approximately 120 MB downloadable model package. The engine source shows `sid`, `lang`, `numSteps` (minimum 4), and playback samples returned at the model sample rate.

A separate Android integration reference in `timmyy123/LLM-Hub` documents the official Supertonic 3 ONNX bundle at approximately 398 MB and the same five female preset styles. It includes a validation record for non-silent output on a desktop JVM and FP16 graph loading on an ARM64 Android device, but explicitly says speaker playback and visual UI testing were not performed. This is useful implementation evidence, not proof of audible quality on the POCO F7.

Integration decision for JOKO: use the sherpa-onnx Supertonic 3 Kotlin API as the leading route to an offline Indonesian female preset test, initially F1–F5, and keep the existing Android TTS fallback. Do not call the presets anime voices: they are female presets, and anime-like expressiveness still needs a listening test. The model's OpenRAIL-M terms and sherpa-onnx dependency/license must be reviewed before shipping. Any reference recording must be user-owned or explicitly authorized; preset voice testing does not require cloning the TikTok speaker.

Next implementation gate: pin a model bundle and checksum, add the runtime and a cancellable model downloader on the feature branch, expose a test-voice screen that plays fixed Indonesian evaluation phrases through each F preset, then build CI APK. Actual POCO F7 playback and user selection of the best sample are required before naming a final JOKO-CHAN voice. No production voice switch is made by this research note.

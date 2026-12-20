# Hai JOKO dataset collection protocol

Status: collection and evaluation specification only. This document does not claim that a trained model exists.

## Product behavior decision

- The wake phrase is exactly **"Hai JOKO"** in Indonesian pronunciation.
- The owner's voice is the primary positive voice during initial tuning.
- Other speakers may also activate JOKO when they say the phrase. The detector is phrase-based, not speaker authentication.
- The model must not be described as recognizing or verifying the owner's identity.

## Recording privacy and consent

- Record only a speaker who has knowingly agreed to contribute their voice for this wake-word project.
- Do not record private conversations, bystanders, or background media as training data.
- Prefer short, deliberate phrase recordings in a controlled session.
- Keep raw recordings on the contributor's device or project-controlled private storage; do not upload them to a public dataset.
- Do not collect names, account details, or other personal information in the audio labels.
- A contributor may decline or withdraw their samples before model training.

## Positive samples

Collect separate, clearly labeled utterances of "Hai JOKO" from:
1. The owner, as the primary voice group.
2. Additional consenting speakers with varied natural voices.

For each consenting speaker, vary natural speaking pace, loudness, distance, and microphone orientation without forcing uncomfortable vocal behavior. Record separate clips rather than long recordings. Keep speaker/session identifiers pseudonymous and access-controlled.

The existing three owner recordings are preliminary examples only. They are not enough to establish robust multi-speaker performance.

## Negative samples

Build a separate negative set containing:
- Ordinary Indonesian sentences that do not contain the wake phrase.
- Similar-sounding phrases and partial phrases.
- Silence and ordinary non-speech room ambience.
- TV/music or other everyday background audio only when the source is permitted and no private conversation is captured.

Negative samples must not be mislabeled as positive. Do not use recordings of people who have not consented.

## Dataset split and evaluation

- Split by speaker and recording session, not by randomly splitting adjacent clips from the same recording.
- Keep a held-out test set that is never used for model tuning.
- Report results separately for the owner's voice and additional speakers.
- Measure false activations per hour, missed detections, detection latency, and performance under quiet and ordinary background conditions.
- Test on the target POCO F7 / HyperOS device for CPU use, memory, battery impact, and screen-off behavior.
- Choose a threshold from validation data; do not assume a default threshold is suitable.

## Audio format and model gate

The current intake validator expects uncompressed WAV, 16 kHz, mono, 16-bit PCM, with short phrase clips. Passing that format check only confirms basic file properties; it does not confirm that the clip contains the correct phrase or that a model will detect it.

Do not bundle a model until its source, training data rights, license, input/output tensor contract, checksum, and evaluation results are documented. Do not substitute an English pretrained wake-word model for "Hai JOKO".

## Runtime safety

- Audio inference must remain on-device.
- Raw microphone audio must not be uploaded or retained by the app.
- The user must explicitly enable microphone listening and be able to pause or stop it.
- Show a persistent Android microphone foreground-service notification while listening.
- If the model or microphone fails to initialize, show an error and keep wake-word listening off.
- After detection, release wake-word microphone capture before handing audio to speech recognition so only one component owns the microphone.
- Do not promise operation after force-stop, reboot, or operating-system termination.

# Hai JOKO — short recording session card

Use this card for the private local dataset. It is a collection and evaluation guide, not a complete model-training recipe.

## Setup
- Use the same phone or microphone for a session when practical.
- Choose a quiet room. Keep the microphone roughly an arm's length away, then make a later session with a slightly different distance.
- Record each utterance as its own clip. Leave a short pause between clips.
- Speak naturally. Do not shout, whisper forcefully, or imitate an artificial voice.
- Do not record anyone else unless they have explicitly agreed. Do not capture conversations or bystanders.

## Real positive clips
Say exactly **"Hai JOKO"** once per clip. Make 5–10 clips per mini-session, then take a break. Across separate sessions, vary ordinary speaking conditions:
- relaxed everyday voice;
- a little faster or slower;
- slightly softer or louder while remaining natural;
- seated and standing;
- microphone at slightly different ordinary positions.

Aim for 30–50 separate real clips from the primary consenting speaker across multiple sessions. These are useful for pronunciation coverage and held-out evaluation; they are not, by themselves, a complete training corpus.

Suggested filenames:
`positive_002.wav`, `positive_003.wav`, and so on, stored under a new session folder for each recording session.

## Negative clips
A negative clip contains speech that does **not** say "Hai JOKO". Use neutral, ordinary sentences. Examples:
- "Selamat pagi, apa kabar?"
- "Tolong buka aplikasi musik."
- "Hari ini saya akan bekerja."
- "Nanti kita lanjutkan lagi."

Keep each negative clip short (about 2–5 seconds). Do not include private conversations, names, addresses, account details, or copyrighted media. Collect a varied set; do not use only one repeated sentence.

## Synthetic-data direction
For scalable training, investigate generating many varied positive examples of the exact phrase "Hai JOKO" with an offline Indonesian TTS voice whose model and output licenses permit the intended use. Use generic voices; do not upload the primary speaker's recordings to a voice-cloning or third-party training service. Synthetic examples supplement real evaluation clips; they do not replace real-device testing.

The upstream openWakeWord custom-model example recommends at least 20,000 generated positive samples as a starting point, plus a large and varied negative dataset. This is a project-specific research target, not a guarantee of accuracy:
https://github.com/dscripka/openWakeWord/blob/main/examples/custom_model.yml

## After recording
1. Convert real clips to WAV PCM, mono, 16 kHz, 16-bit.
2. Listen to every clip and verify the positive/negative label.
3. Record pseudonymous speaker ID, session ID, transcript, and explicit consent in the private manifest.
4. Run the repository audio validator on the positive and negative folders.
5. Keep all raw audio, processed audio, and manifests off GitHub.

A technically valid WAV is not automatically a valid training example. Human review and consent confirmation are required. Keep separate recording sessions and speakers intact when creating train, validation, and test splits.

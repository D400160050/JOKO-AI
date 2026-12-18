# JOKO-CHAN voice evaluation pack

Status: evaluation specification only. No voice engine has passed POCO F7 playback testing yet.

## Non-negotiable voice identity
JOKO-CHAN's target is an original feminine anime-inspired character voice:
- cute, bright, cheerful, warm, and expressive;
- lively but not shrill, childish caricature, or excessively high-pitched;
- natural Indonesian pronunciation and comfortable pacing;
- clear consonants and vowels, with no metallic, buzzy, or robotic artifacts;
- distinct emotional delivery while retaining a consistent character identity.

Do not imitate a named anime character, actor, streamer, or identifiable person's voice. Use only properly licensed model assets and original voice-conditioning material.

## Fixed Indonesian listening corpus
Use exactly the same phrases for every candidate and every model revision. Keep the source text unchanged so comparisons are fair.

### Short everyday responses
1. "Hai! Aku JOKO-CHAN. Senang bisa ngobrol lagi sama kamu!"
2. "Oke, siap! Kita lanjutkan pelan-pelan, ya."
3. "Sebentar, aku sedang memeriksa informasinya."
4. "Wah, berhasil! Ada yang mau kamu tanyakan lagi?"

### Pronunciation and mixed words
5. "Poco F7 sudah terhubung ke Wi-Fi lima gigahertz."
6. "Buka pengaturan, pilih Bluetooth, lalu aktifkan perangkat."
7. "Tanggal delapan belas Desember dua ribu dua puluh enam."
8. "CPU, GPU, RAM, dan baterai sedang diperiksa."

### Natural conversational prosody
9. "Hmm... kalau begitu, kita coba cara yang lebih sederhana."
10. "Eh, tunggu dulu! Sepertinya ada satu hal yang perlu diperiksa."
11. "Tenang, aku jelaskan satu per satu supaya mudah dipahami."
12. "Terima kasih sudah menunggu. Aku siap membantu!"

### Longer utterance and punctuation
13. "Pertama, sambungkan ponsel ke internet. Setelah model suara selesai diunduh dan diperiksa, JOKO-CHAN bisa membacakan teks secara offline."
14. "Kalau kamu sedang berada di tempat ramai, kamu juga bisa mengetik pesan. Mode suara dan mode teks dapat dipilih sesuai kebutuhan."

## Listening scorecard
Score each dimension from 1 (poor) to 5 (excellent). Listen on the POCO F7 speaker and headphones at a comfortable, consistent volume.

| Dimension | What to listen for |
|---|---|
| Character identity | Clearly feminine, cute, cheerful, warm, anime-inspired; not just high pitch |
| Indonesian clarity | Correct words, natural syllables, understandable names and abbreviations |
| Prosody | Natural emphasis, pauses, questions, excitement, and reassuring tone |
| Audio quality | No clipping, metallic artifacts, glitches, or unnatural gaps |
| Consistency | Same recognizable character voice across short and long phrases |
| Responsiveness | Time to first audio and total synthesis time are practical for conversation |

Record cold-start time separately from warm synthesis time. Record model download size, installed storage, peak memory if available, battery impact, and device temperature. Do not compare timings from different devices as if they were POCO F7 results.

## Candidate test order
1. Keep Android TTS as the working fallback.
2. Test a lightweight Indonesian voice only as a language/latency baseline; it does not pass if it sounds like a newsreader rather than JOKO-CHAN.
3. Test Chatterbox ExecuTorch only after matching the exact Android app revision, exported module signatures, assets, and runtime version.
4. Consider other Android-ready candidates only when Indonesian support, license, runtime, and model artifacts are verified.

## Pass / fail gates
A candidate cannot become the default JOKO-CHAN voice unless:
- all fixed phrases synthesize without crashes or missing audio;
- Indonesian remains intelligible in long phrases and abbreviations;
- character identity, prosody, and consistency each score at least 4/5 in listening review;
- no unacceptable heat, memory pressure, or battery drain appears during repeated use;
- local synthesis works in airplane mode after model download;
- model download has checksum verification and safe retry;
- Android TTS fallback still works when the model is missing or fails.

A model that is small and fast but fails character identity is a research baseline only, not the selected JOKO-CHAN voice.

## User-provided voice reference (18 Dec 2026)
- A 20.6-second TikTok video was supplied in this conversation and its audio track was extracted locally to a mono 24 kHz WAV for future evaluation.
- Treat that clip as a **style reference** for the intended energy, pitch movement, pacing, and expressive delivery. It is not yet an approved training/voice-cloning asset, and no claim is made that its speaker identity has been reproduced.
- The clip has not yet been audibly scored against the listening scorecard on a POCO F7. Do not infer a voice model, speaker embedding, or quality score from file metadata or automatic pitch estimates.
- Before using the recording as conditioning/training material, confirm that the recording is licensed or that the speaker has authorized that use. Otherwise, use it only to describe broad vocal qualities and create an original JOKO-CHAN voice.
- Next evaluation: compare candidate-generated versions of all 14 fixed phrases against the reference's broad style, then perform the pass/fail gates above on the target device.


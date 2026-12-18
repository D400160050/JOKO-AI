package com.pamungkas.jokoai

/**
 * Lifecycle contract for an on-device wake-word detector.
 *
 * The concrete openWakeWord Android implementation captures microphone audio
 * internally. The owning foreground service controls this detector's lifecycle
 * and must ensure no speech-recognition component is using the microphone at
 * the same time.
 *
 * Implementations must process audio locally and must not upload or persist
 * microphone audio.
 */
interface WakeWordDetector {
    interface Listener {
        /** Called only after the implementation confirms microphone capture is active. */
        fun onListeningStarted() {}
        /** Called only after the implementation positively verifies microphone capture is active. */
        fun onListeningStarted() { }
        fun onWakeWordDetected()
        fun onDetectorError(message: String)
    }

    /** Load local models/resources without starting microphone capture. */
    fun prepare(listener: Listener)

    /** Begin local wake-word detection. Requires RECORD_AUDIO permission. */
    fun start()

    /** Stop microphone capture and audio processing. */
    fun stop()

    /** Release model and native resources when the owner is destroyed. */
    fun release()
}

/** Stable internal event name for the phrase this app is designed to detect. */
object WakeWordEvents {
    const val PHRASE = "hai_joko"
}

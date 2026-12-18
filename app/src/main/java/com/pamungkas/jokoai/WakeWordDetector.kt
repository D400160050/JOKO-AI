package com.pamungkas.jokoai

/**
 * Lifecycle contract for an on-device wake-word detector.
 *
 * The foreground service owns microphone lifecycle. Implementations must
 * process audio locally and must not upload or persist microphone audio.
 */
interface WakeWordDetector {
    interface Listener {
        /**
         * Called only after the implementation positively verifies that
         * microphone capture is active. Implementations that cannot verify
         * capture must leave the service in STARTING.
         */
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

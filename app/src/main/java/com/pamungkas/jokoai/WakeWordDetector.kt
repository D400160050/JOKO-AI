package com.pamungkas.jokoai

/**
 * Contract for an on-device wake-word engine.
 *
 * Implementations must process audio locally and must not upload or persist
 * microphone audio. The engine is not started by this interface; a dedicated
 * foreground microphone service will own the audio source after the user
 * explicitly enables the feature and grants RECORD_AUDIO permission.
 */
interface WakeWordDetector {
    interface Listener {
        fun onWakeWordDetected()
        fun onDetectorError(message: String)
    }

    /**
     * Prepare the local model/resources. This must not begin microphone capture.
     */
    fun prepare(listener: Listener)

    /**
     * Begin phrase detection using an audio source supplied by the owning
     * foreground service. The concrete engine must document its audio format.
     */
    fun start()

    /**
     * Stop processing immediately and release active audio resources.
     */
    fun stop()

    /**
     * Release model and native resources when the service is destroyed.
     */
    fun release()
}

/**
 * Stable internal event names used to connect the detector to the app.
 */
object WakeWordEvents {
    const val PHRASE = "hai_joko"
}

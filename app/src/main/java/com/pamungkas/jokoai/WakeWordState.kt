package com.pamungkas.jokoai

/**
 * Lifecycle states for the future on-device "Hai JOKO" detector.
 *
 * This class deliberately does not access the microphone. Audio capture and
 * phrase detection must be implemented by a dedicated foreground service,
 * after runtime permission has been granted and the user has explicitly
 * enabled wake-word mode.
 */
enum class WakeWordStatus {
    STOPPED,
    PERMISSION_REQUIRED,
    READY,
    LISTENING,
    DETECTED,
    ERROR
}

/**
 * UI-independent state holder for the wake-word feature.
 *
 * The Activity/service can observe changes and render status text or update
 * the character animation. Keep microphone ownership in one service only.
 */
class WakeWordStateController(
    initialStatus: WakeWordStatus = WakeWordStatus.STOPPED,
    private val onStatusChanged: ((WakeWordStatus) -> Unit)? = null
) {
    var status: WakeWordStatus = initialStatus
        private set

    fun setStatus(next: WakeWordStatus) {
        if (status == next) return
        status = next
        onStatusChanged?.invoke(next)
    }

    fun onPermissionGranted() = setStatus(WakeWordStatus.READY)

    fun onPermissionDenied() = setStatus(WakeWordStatus.PERMISSION_REQUIRED)

    fun onListeningStarted() {
        if (status == WakeWordStatus.READY || status == WakeWordStatus.DETECTED) {
            setStatus(WakeWordStatus.LISTENING)
        }
    }

    fun onPhraseDetected() {
        if (status == WakeWordStatus.LISTENING) {
            setStatus(WakeWordStatus.DETECTED)
        }
    }

    fun stop() = setStatus(WakeWordStatus.STOPPED)

    fun fail() = setStatus(WakeWordStatus.ERROR)
}

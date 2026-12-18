package com.pamungkas.jokoai

/**
 * Lifecycle states for the opt-in, on-device "Hai JOKO" wake-word feature.
 * Microphone ownership belongs exclusively to WakeWordService.
 */
enum class WakeWordStatus {
    STOPPED,
    PERMISSION_REQUIRED,
    READY,
    STARTING,
    LISTENING,
    PAUSED,
    DETECTED,
    MODEL_MISSING,
    ERROR
}

/** UI-independent state holder; it never accesses the microphone. */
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
    fun onStartRequested() = setStatus(WakeWordStatus.STARTING)

    fun onListeningStarted() {
        if (status == WakeWordStatus.READY || status == WakeWordStatus.STARTING ||
            status == WakeWordStatus.DETECTED || status == WakeWordStatus.PAUSED) {
            setStatus(WakeWordStatus.LISTENING)
        }
    }

    fun onPhraseDetected() {
        if (status == WakeWordStatus.LISTENING) setStatus(WakeWordStatus.DETECTED)
    }

    fun pause() = setStatus(WakeWordStatus.PAUSED)
    fun stop() = setStatus(WakeWordStatus.STOPPED)
    fun fail() = setStatus(WakeWordStatus.ERROR)
}

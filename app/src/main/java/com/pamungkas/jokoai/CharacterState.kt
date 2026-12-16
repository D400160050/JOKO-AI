package com.pamungkas.jokoai

/**
 * UI-independent character states shared by the floating companion,
 * voice pipeline, and future 3D renderer.
 *
 * The renderer should map these states to animation clips in the rigged GLB:
 * IDLE -> "idle", LISTENING -> "listen", THINKING -> "idle"/"think",
 * SPEAKING -> "speak", HAPPY -> "happy", WALKING -> "walk",
 * SITTING -> "sit", SLEEPING -> "sleep".
 */
enum class CharacterState(val animationClip: String) {
    IDLE("idle"),
    LISTENING("listen"),
    THINKING("think"),
    SPEAKING("speak"),
    HAPPY("happy"),
    WALKING("walk"),
    SITTING("sit"),
    SLEEPING("sleep")
}

/**
 * Small state holder that can be observed by an overlay renderer.
 * Android UI components should observe it on the main thread.
 */
class CharacterStateController(
    initialState: CharacterState = CharacterState.IDLE,
    private val onStateChanged: ((CharacterState) -> Unit)? = null
) {
    var state: CharacterState = initialState
        private set

    fun setState(next: CharacterState) {
        if (state == next) return
        state = next
        onStateChanged?.invoke(next)
    }

    fun resetToIdle() = setState(CharacterState.IDLE)
}

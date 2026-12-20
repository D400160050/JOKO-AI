package com.pamungkas.jokoai

import android.view.View
import android.widget.ImageView

/**
 * Rendering boundary for the floating companion.
 *
 * The current implementation is deliberately a 2D fallback. A GLB renderer
 * can implement this interface later without changing CompanionService.
 */
interface CharacterRenderer {
    fun attach(view: ImageView)
    fun setState(state: CharacterState)
    fun dispose()
}

/**
 * Safe image-based renderer used until a validated GLB runtime is integrated.
 * State changes are visible through accessibility text and restrained view
 * transforms; this does not claim to render a 3D model or play GLB clips.
 */
class ImageCharacterRenderer : CharacterRenderer {
    private var imageView: ImageView? = null
    private var currentState: CharacterState = CharacterState.IDLE

    override fun attach(view: ImageView) {
        imageView = view
        view.setImageResource(R.drawable.joko_character)
        view.scaleType = ImageView.ScaleType.FIT_CENTER
        renderState()
    }

    override fun setState(state: CharacterState) {
        currentState = state
        renderState()
    }

    private fun renderState() {
        val view = imageView ?: return
        view.animate().cancel()
        view.alpha = 1f
        view.scaleX = 1f
        view.scaleY = 1f
        view.contentDescription = when (currentState) {
            CharacterState.IDLE -> "JOKO-CHAN sedang menunggu"
            CharacterState.LISTENING -> "JOKO-CHAN sedang mendengarkan"
            CharacterState.THINKING -> "JOKO-CHAN sedang berpikir"
            CharacterState.SPEAKING -> "JOKO-CHAN sedang berbicara"
            CharacterState.HAPPY -> "JOKO-CHAN sedang senang"
            CharacterState.WALKING -> "JOKO-CHAN"
            CharacterState.SITTING -> "JOKO-CHAN"
            CharacterState.SLEEPING -> "JOKO-CHAN sedang beristirahat"
        }
        when (currentState) {
            CharacterState.LISTENING -> {
                view.animate().scaleX(1.035f).scaleY(1.035f).setDuration(220).start()
            }
            CharacterState.THINKING -> {
                view.animate().alpha(0.88f).setDuration(260).start()
            }
            CharacterState.SPEAKING -> {
                view.animate().scaleX(1.025f).scaleY(1.025f).setDuration(180).start()
            }
            CharacterState.HAPPY -> {
                view.animate().scaleX(1.05f).scaleY(1.05f).setDuration(240).start()
            }
            else -> Unit
        }
    }

    override fun dispose() {
        imageView?.animate()?.cancel()
        imageView = null
    }
}

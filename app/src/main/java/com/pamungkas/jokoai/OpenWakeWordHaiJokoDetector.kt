package com.pamungkas.jokoai

import android.content.Context
import com.openwakeword.OpenWakeWord

/**
 * openWakeWord adapter for the project-specific ONNX classifier.
 *
 * The app must provide app/src/main/assets/hai_joko.onnx. This is a custom
 * model, not one of the vendor's bundled English models.
 */
internal class OpenWakeWordHaiJokoDetector(
    context: Context
) : WakeWordDetector {
    private val appContext = context.applicationContext
    private var engine: OpenWakeWord? = null
    private var listener: WakeWordDetector.Listener? = null

    override fun prepare(listener: WakeWordDetector.Listener) {
        this.listener = listener
        try {
            // Fail clearly instead of silently using an unrelated built-in phrase.
            appContext.assets.open(MODEL_ASSET).use { /* existence check only */ }
            engine = OpenWakeWord.Builder(appContext)
                .setModelAsset(MODEL_ASSET)
                .setThreshold(DEFAULT_THRESHOLD)
                .setDebounceMs(DEBOUNCE_MS)
                .build()
        } catch (error: Exception) {
            engine?.release()
            engine = null
            listener.onDetectorError(
                if (error.message?.contains("hai_joko", ignoreCase = true) == true) {
                    "Model Hai JOKO tidak dapat dibaca."
                } else {
                    "Model hai_joko.onnx belum tersedia atau tidak valid. Tambahkan model ONNX yang sudah diuji."
                }
            )
        }
    }

    override fun start() {
        val activeEngine = engine
        if (activeEngine == null) {
            listener?.onDetectorError("Detektor belum siap. Periksa model Hai JOKO.")
            return
        }
        try {
            activeEngine.start { score ->
                if (score >= DEFAULT_THRESHOLD) listener?.onWakeWordDetected()
            }
        } catch (error: Exception) {
            listener?.onDetectorError("Gagal memulai detektor: ${error.localizedMessage ?: "kesalahan audio"}")
        }
    }

    override fun stop() {
        try { engine?.stop() } catch (_: Exception) { }
    }

    override fun release() {
        try { engine?.stop() } catch (_: Exception) { }
        try { engine?.release() } catch (_: Exception) { }
        engine = null
        listener = null
    }

    companion object {
        const val MODEL_ASSET = "hai_joko.onnx"
        private const val DEFAULT_THRESHOLD = 0.55f
        private const val DEBOUNCE_MS = 2500L
    }
}

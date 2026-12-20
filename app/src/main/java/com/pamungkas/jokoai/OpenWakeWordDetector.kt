package com.pamungkas.jokoai

import android.content.Context
import android.util.Log
import com.openwakeword.OpenWakeWord
import java.io.IOException

/**
 * openWakeWord adapter for a project-owned ONNX classifier.
 *
 * Expected asset: app/src/main/assets/wakeword/hai_joko.onnx
 * The custom classifier is intentionally not replaced by an English built-in
 * phrase model. Missing model files produce an error instead of false readiness.
 */
class OpenWakeWordDetector(
    context: Context,
    private val modelAsset: String = "wakeword/hai_joko.onnx",
    private val threshold: Float = 0.5f
) : WakeWordDetector {
    private val appContext = context.applicationContext
    private var detector: OpenWakeWord? = null
    private var listener: WakeWordDetector.Listener? = null
    private var prepared = false

    override fun prepare(listener: WakeWordDetector.Listener) {
        this.listener = listener
        try {
            appContext.assets.open(modelAsset).use { /* Verify model asset exists. */ }
            detector = OpenWakeWord.Builder(appContext)
                .setModelAsset(modelAsset)
                .setThreshold(threshold)
                .setDebounceMs(2500L)
                .build()
            prepared = true
        } catch (error: IOException) {
            prepared = false
            listener.onDetectorError("Model wake word belum tersedia: $modelAsset")
        } catch (error: Exception) {
            prepared = false
            Log.e(TAG, "Unable to prepare openWakeWord", error)
            listener.onDetectorError("Gagal menyiapkan mesin wake word: ${error.localizedMessage ?: "unknown error"}")
        }
    }

    override fun start() {
        val active = detector
        if (!prepared || active == null) {
            listener?.onDetectorError("Mesin wake word belum siap. Periksa model Hai JOKO.")
            return
        }
        try {
            active.start {
                listener?.onWakeWordDetected()
            }
        } catch (error: Exception) {
            Log.e(TAG, "Unable to start openWakeWord", error)
            listener?.onDetectorError("Gagal memulai deteksi: ${error.localizedMessage ?: "unknown error"}")
        }
    }

    override fun stop() {
        try { detector?.stop() } catch (error: Exception) {
            Log.w(TAG, "Error stopping detector", error)
        }
    }

    override fun release() {
        try { detector?.stop() } catch (_: Exception) { }
        try { detector?.release() } catch (error: Exception) {
            Log.w(TAG, "Error releasing detector", error)
        }
        detector = null
        listener = null
        prepared = false
    }

    companion object {
        private const val TAG = "OpenWakeWordDetector"
    }
}

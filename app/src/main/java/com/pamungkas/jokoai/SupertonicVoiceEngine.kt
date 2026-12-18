package com.pamungkas.jokoai

import android.content.Context
import com.k2fsa.sherpa.onnx.GenerationConfig
import com.k2fsa.sherpa.onnx.OfflineTts
import com.k2fsa.sherpa.onnx.OfflineTtsConfig
import com.k2fsa.sherpa.onnx.OfflineTtsModelConfig
import com.k2fsa.sherpa.onnx.OfflineTtsSupertonicModelConfig
import java.io.File

/** Offline Indonesian Supertonic 3 engine. All synthesis runs on caller's worker thread. */
internal class SupertonicVoiceEngine(context: Context) {
    private val appContext = context.applicationContext
    @Volatile private var engine: OfflineTts? = null

    @Synchronized
    fun load(): Boolean {
        if (engine != null) return true
        val dir = SupertonicModelManager.modelDirectory(appContext) ?: return false
        fun path(name: String) = File(dir, name).absolutePath
        val model = OfflineTtsSupertonicModelConfig(
            durationPredictor = path("duration_predictor.int8.onnx"),
            textEncoder = path("text_encoder.int8.onnx"),
            vectorEstimator = path("vector_estimator.int8.onnx"),
            vocoder = path("vocoder.int8.onnx"),
            ttsJson = path("tts.json"),
            unicodeIndexer = path("unicode_indexer.bin"),
            voiceStyle = path("voice.bin")
        )
        engine = OfflineTts(
            assetManager = null,
            config = OfflineTtsConfig(
                model = OfflineTtsModelConfig(
                    supertonic = model,
                    numThreads = 2,
                    provider = "cpu"
                ),
                maxNumSentences = 1
            )
        )
        return true
    }

    @Synchronized
    fun synthesize(text: String, speakerId: Int, speed: Float = 1.0f): Pair<FloatArray, Int>? {
        require(speakerId in 5..9) { "Pilih preset perempuan F1–F5." }
        if (text.isBlank() || !load()) return null
        val config = GenerationConfig().apply {
            sid = speakerId
            this.speed = speed
            numSteps = 5
            extra = mapOf("lang" to "id")
        }
        val audio = engine!!.generateWithConfig(text = text.take(450), config = config)
        return audio.samples to audio.sampleRate
    }

    @Synchronized
    fun release() {
        engine?.release()
        engine = null
    }
}

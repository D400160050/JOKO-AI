package com.pamungkas.jokoai

import android.content.Context
import com.k2fsa.sherpa.onnx.GenerationConfig
import com.k2fsa.sherpa.onnx.OfflineTts
import com.k2fsa.sherpa.onnx.OfflineTtsConfig
import com.k2fsa.sherpa.onnx.OfflineTtsModelConfig
import com.k2fsa.sherpa.onnx.OfflineTtsSupertonicModelConfig
import java.io.File

internal data class JokoSynthAudio(val samples: FloatArray, val sampleRate: Int)

/** Supertonic 3 offline Indonesian synthesis. Call synth() from a worker thread. */
internal class SupertonicVoiceEngine(context: Context) {
    private val appContext = context.applicationContext
    @Volatile private var tts: OfflineTts? = null
    @Volatile private var loadedThreads = -1
    var numThreads = 2

    val ready: Boolean get() = tts != null
    val numSpeakers: Int get() = tts?.numSpeakers() ?: 0

    @Synchronized
    fun ensureLoaded(): Boolean {
        if (tts != null && loadedThreads == numThreads) return true
        val dir = SupertonicModelManager.modelDirectory(appContext) ?: return false
        tts?.release()
        fun p(name: String) = File(dir, name).absolutePath
        val model = OfflineTtsSupertonicModelConfig(
            durationPredictor = p("duration_predictor.int8.onnx"),
            textEncoder = p("text_encoder.int8.onnx"),
            vectorEstimator = p("vector_estimator.int8.onnx"),
            vocoder = p("vocoder.int8.onnx"),
            ttsJson = p("tts.json"),
            unicodeIndexer = p("unicode_indexer.bin"),
            voiceStyle = p("voice.bin")
        )
        tts = OfflineTts(
            assetManager = null,
            config = OfflineTtsConfig(
                model = OfflineTtsModelConfig(
                    supertonic = model,
                    numThreads = numThreads,
                    provider = "cpu"
                ),
                maxNumSentences = 1
            )
        )
        loadedThreads = numThreads
        return true
    }

    @Synchronized
    fun synth(text: String, speakerId: Int, speed: Float = 1.0f, steps: Int = 5): JokoSynthAudio? {
        require(speakerId in 0..9) { "Speaker ID Supertonic harus berada pada rentang 0–9 (M1–M5 atau F1–F5)." }
        if (text.isBlank() || !ensureLoaded()) return null
        val config = GenerationConfig().apply {
            sid = speakerId
            this.speed = speed
            numSteps = steps.coerceAtLeast(4)
            extra = mapOf("lang" to "id")
        }
        val audio = tts!!.generateWithConfig(text = text.take(450), config = config)
        val samples = audio.samples
        var peak = 0f
        for (sample in samples) peak = maxOf(peak, kotlin.math.abs(sample))
        if (peak > 1f) {
            val gain = 0.98f / peak
            for (i in samples.indices) samples[i] *= gain
        }
        return JokoSynthAudio(samples, audio.sampleRate)
    }

    @Synchronized
    fun release() {
        tts?.release()
        tts = null
        loadedThreads = -1
    }
}

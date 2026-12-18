package com.pamungkas.jokoai

import android.content.Context
import android.media.AudioFormat
import android.media.AudioRecord
import android.media.MediaRecorder
import android.util.Log
import com.k2fsa.sherpa.onnx.FeatureConfig
import com.k2fsa.sherpa.onnx.KeywordSpotter
import com.k2fsa.sherpa.onnx.KeywordSpotterConfig
import com.k2fsa.sherpa.onnx.OnlineModelConfig
import com.k2fsa.sherpa.onnx.OnlineStream
import com.k2fsa.sherpa.onnx.OnlineTransducerModelConfig
import kotlin.concurrent.thread

/**
 * sherpa-onnx streaming KWS adapter.
 *
 * Required, separately validated model assets:
 * wakeword/sherpa/encoder.onnx
 * wakeword/sherpa/decoder.onnx
 * wakeword/sherpa/joiner.onnx
 * wakeword/sherpa/tokens.txt
 *
 * No pretrained Chinese/English model is bundled or treated as an Indonesian model.
 */
class SherpaOnnxDetector(
    context: Context,
    private val keyword: String = "hai joko",
    private val modelDirectory: String = "wakeword/sherpa"
) : WakeWordDetector {
    private val appContext = context.applicationContext
    @Volatile private var running = false
    @Volatile private var released = false
    private var spotter: KeywordSpotter? = null
    private var stream: OnlineStream? = null
    private var recorder: AudioRecord? = null
    private var worker: Thread? = null
    private var listener: WakeWordDetector.Listener? = null

    override fun prepare(listener: WakeWordDetector.Listener) {
        this.listener = listener
        try {
            val required = listOf(
                "$modelDirectory/encoder.onnx",
                "$modelDirectory/decoder.onnx",
                "$modelDirectory/joiner.onnx",
                "$modelDirectory/tokens.txt"
            )
            val missing = required.filterNot(::assetExists)
            if (missing.isNotEmpty()) {
                listener.onDetectorError(
                    "Model Hai JOKO belum tersedia. File belum ada: ${missing.joinToString()}"
                )
                return
            }

            val model = OnlineModelConfig(
                transducer = OnlineTransducerModelConfig(
                    encoder = required[0],
                    decoder = required[1],
                    joiner = required[2]
                ),
                tokens = required[3],
                numThreads = 2,
                provider = "cpu",
                modelType = "zipformer2"
            )
            val config = KeywordSpotterConfig(
                featConfig = FeatureConfig(sampleRate = SAMPLE_RATE, featureDim = 80),
                modelConfig = model,
                keywordsScore = 1.5f,
                keywordsThreshold = 0.25f
            )
            spotter = KeywordSpotter(appContext.assets, config)
            stream = spotter?.createStream(keyword)
            if (stream == null || stream?.ptr == 0L) {
                throw IllegalStateException("Gagal membuat stream keyword Hai JOKO")
            }
        } catch (error: Exception) {
            Log.e(TAG, "Failed to prepare sherpa-onnx KWS", error)
            releaseModel()
            listener.onDetectorError(
                "Gagal memuat mesin Hai JOKO: ${error.localizedMessage ?: "kesalahan model"}"
            )
        }
    }

    override fun start() {
        if (released) {
            listener?.onDetectorError("Mesin Hai JOKO sudah dilepas. Siapkan ulang sebelum digunakan.")
            return
        }
        if (spotter == null || stream == null) {
            listener?.onDetectorError("Model Hai JOKO belum tersedia atau belum berhasil dimuat.")
            return
        }
        if (running) return

        try {
            val minBuffer = AudioRecord.getMinBufferSize(
                SAMPLE_RATE,
                AudioFormat.CHANNEL_IN_MONO,
                AudioFormat.ENCODING_PCM_16BIT
            )
            if (minBuffer <= 0) {
                throw IllegalStateException("Konfigurasi buffer mikrofon tidak didukung: $minBuffer")
            }

            val audio = AudioRecord(
                MediaRecorder.AudioSource.MIC,
                SAMPLE_RATE,
                AudioFormat.CHANNEL_IN_MONO,
                AudioFormat.ENCODING_PCM_16BIT,
                maxOf(minBuffer * 2, FRAME_SAMPLES * 2 * 2)
            )
            if (audio.state != AudioRecord.STATE_INITIALIZED) {
                audio.release()
                throw IllegalStateException("AudioRecord gagal diinisialisasi")
            }

            audio.startRecording()
            if (audio.recordingState != AudioRecord.RECORDSTATE_RECORDING) {
                audio.release()
                throw IllegalStateException("Mikrofon tidak masuk status RECORDING")
            }

            recorder = audio
            running = true
            listener?.onListeningStarted()
            worker = thread(name = "joko-sherpa-kws", start = true) {
                processAudio(audio)
            }
        } catch (error: Exception) {
            Log.e(TAG, "Unable to start microphone/KWS", error)
            running = false
            listener?.onDetectorError(
                "Mikrofon Hai JOKO gagal aktif: ${error.localizedMessage ?: "kesalahan audio"}"
            )
        }
    }

    private fun processAudio(audio: AudioRecord) {
        val samples = ShortArray(FRAME_SAMPLES)
        try {
            while (running) {
                val count = audio.read(samples, 0, samples.size)
                if (count > 0) {
                    val floats = FloatArray(count) { samples[it] / 32768.0f }
                    val activeStream = stream ?: throw IllegalStateException("KWS stream hilang")
                    val activeSpotter = spotter ?: throw IllegalStateException("KWS model hilang")
                    activeStream.acceptWaveform(floats, SAMPLE_RATE)
                    while (activeSpotter.isReady(activeStream)) {
                        activeSpotter.decode(activeStream)
                        val detected = activeSpotter.getResult(activeStream).keyword.trim()
                        if (detected.equals(keyword, ignoreCase = true)) {
                            running = false
                            listener?.onWakeWordDetected()
                            return
                        }
                        if (detected.isNotEmpty()) activeSpotter.reset(activeStream)
                    }
                } else if (count < 0 && running) {
                    throw IllegalStateException("AudioRecord.read gagal: $count")
                }
            }
        } catch (error: Exception) {
            if (running) {
                Log.e(TAG, "KWS audio loop failed", error)
                running = false
                listener?.onDetectorError(
                    "Pembacaan audio Hai JOKO gagal: ${error.localizedMessage ?: "kesalahan audio"}"
                )
            }
        } finally {
            cleanupAudio(audio)
        }
    }

    override fun stop() {
        running = false
        val audio = recorder
        try {
            if (audio?.recordingState == AudioRecord.RECORDSTATE_RECORDING) audio.stop()
        } catch (error: Exception) {
            Log.w(TAG, "Error stopping AudioRecord", error)
        }
        val activeWorker = worker
        if (activeWorker != null && activeWorker !== Thread.currentThread()) {
            try { activeWorker.join(STOP_TIMEOUT_MS) } catch (_: InterruptedException) {
                Thread.currentThread().interrupt()
            }
        }
        if (activeWorker == null || !activeWorker.isAlive) {
            audio?.let(::cleanupAudio)
            worker = null
        }
    }

    override fun release() {
        stop()
        if (worker?.isAlive == true) {
            Log.w(TAG, "KWS worker did not stop; defer native model release")
            return
        }
        releaseModel()
        released = true
        listener = null
    }

    @Synchronized
    private fun cleanupAudio(audio: AudioRecord) {
        if (recorder === audio) recorder = null
        try {
            if (audio.recordingState == AudioRecord.RECORDSTATE_RECORDING) audio.stop()
        } catch (_: Exception) { }
        try { audio.release() } catch (_: Exception) { }
        if (worker === Thread.currentThread()) worker = null
    }

    @Synchronized
    private fun releaseModel() {
        try { stream?.release() } catch (_: Exception) { }
        stream = null
        try { spotter?.release() } catch (_: Exception) { }
        spotter = null
    }

    private fun assetExists(path: String): Boolean {
        val parent = path.substringBeforeLast('/', "")
        val name = path.substringAfterLast('/')
        return appContext.assets.list(parent)?.contains(name) == true
    }

    companion object {
        private const val TAG = "SherpaOnnxDetector"
        private const val SAMPLE_RATE = 16000
        private const val FRAME_SAMPLES = 1600
        private const val STOP_TIMEOUT_MS = 3000L
    }
}

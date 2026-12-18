package com.pamungkas.jokoai

import android.content.Context
import android.media.MediaPlayer
import android.os.Handler
import android.os.Looper
import org.json.JSONObject
import java.io.File
import java.net.URL
import java.util.concurrent.atomic.AtomicBoolean
import javax.net.ssl.HttpsURLConnection
import kotlin.concurrent.thread

/** Optional HTTPS-only client for the PC-hosted JOKO neural TTS service. */
internal class LocalNeuralTts(context: Context) {
    private val appContext = context.applicationContext
    private val mainHandler = Handler(Looper.getMainLooper())
    @Volatile private var player: MediaPlayer? = null
    private val stopped = AtomicBoolean(false)

    fun speak(baseUrl: String, token: String, text: String, onStarted: () -> Unit,
              onFinished: () -> Unit, onUnavailable: (String) -> Unit) {
        val normalized = baseUrl.trim().trimEnd('/')
        if (!normalized.startsWith("https://", true) || token.isBlank() || text.isBlank()) {
            onUnavailable("Atur alamat HTTPS dan token server TTS terlebih dahulu.")
            return
        }
        stopped.set(false)
        thread(name = "joko-neural-tts") {
            var connection: HttpsURLConnection? = null
            var audioFile: File? = null
            try {
                val endpoint = URL("$normalized/tts")
                connection = (endpoint.openConnection() as HttpsURLConnection).apply {
                    requestMethod = "POST"
                    connectTimeout = 10000
                    readTimeout = 90000
                    doOutput = true
                    setRequestProperty("Authorization", "Bearer $token")
                    setRequestProperty("Content-Type", "application/json; charset=utf-8")
                    setRequestProperty("Accept", "audio/wav")
                }
                val body = JSONObject().put("text", text.take(900)).toString()
                connection.outputStream.use { it.write(body.toByteArray(Charsets.UTF_8)) }
                val status = connection.responseCode
                if (status !in 200..299) {
                    val detail = connection.errorStream?.bufferedReader()?.use { it.readText() }?.take(200).orEmpty()
                    throw IllegalStateException("Server TTS HTTP $status $detail")
                }
                if (!connection.contentType.orEmpty().contains("audio/wav", true)) {
                    throw IllegalStateException("Respons server bukan audio WAV.")
                }
                val outputFile = File.createTempFile("joko-tts-", ".wav", appContext.cacheDir)
                audioFile = outputFile
                connection.inputStream.use { input ->
                    outputFile.outputStream().use { output ->
                        val buffer = ByteArray(8192)
                        var total = 0L
                        while (true) {
                            val count = input.read(buffer)
                            if (count < 0) break
                            total += count
                            if (total > 20L * 1024L * 1024L) throw IllegalStateException("Audio melebihi 20 MB.")
                            output.write(buffer, 0, count)
                        }
                    }
                }
                if (stopped.get()) return@thread
                val readyFile = audioFile ?: return@thread
                mainHandler.post {
                    if (stopped.get()) { readyFile.delete(); return@post }
                    try {
                        val media = MediaPlayer()
                        player = media
                        media.setDataSource(readyFile.absolutePath)
                        media.setOnPreparedListener {
                            if (stopped.get()) {
                                it.release()
                                readyFile.delete()
                                return@setOnPreparedListener
                            }
                            onStarted()
                            it.start()
                        }
                        media.setOnCompletionListener {
                            it.release()
                            if (player === it) player = null
                            readyFile.delete()
                            onFinished()
                        }
                        media.setOnErrorListener { mp, _, _ ->
                            mp.release()
                            if (player === mp) player = null
                            readyFile.delete()
                            onUnavailable("Audio neural tidak dapat diputar.")
                            true
                        }
                        media.prepareAsync()
                    } catch (error: Exception) {
                        readyFile.delete()
                        onUnavailable(error.localizedMessage ?: "Gagal memutar audio.")
                    }
                }
            } catch (error: Exception) {
                audioFile?.delete()
                if (!stopped.get()) mainHandler.post {
                    if (!stopped.get()) onUnavailable(error.localizedMessage ?: "Server suara tidak tersedia.")
                }
            } finally {
                connection?.disconnect()
            }
        }
    }

    fun stop() {
        stopped.set(true)
        mainHandler.post {
            try { player?.stop() } catch (_: Exception) { }
            try { player?.release() } catch (_: Exception) { }
            player = null
        }
    }
}
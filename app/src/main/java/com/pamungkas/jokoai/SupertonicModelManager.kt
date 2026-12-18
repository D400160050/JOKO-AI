package com.pamungkas.jokoai

import android.content.Context
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.withContext
import java.io.BufferedInputStream
import java.io.File
import java.io.FileOutputStream
import java.net.HttpURLConnection
import java.net.URL
import java.security.MessageDigest
import java.util.zip.ZipInputStream

internal object SupertonicModelManager {
    private const val URL_MODEL = "https://github.com/chukfinley/supertonic-tts/releases/download/model-v1/supertonic3-model.zip"
    private const val SHA256 = "34dcc85eb9e743d7dd2875d151149ea4d9b4f13890f8068db10aae8bdcbc7843"
    private const val MAX_BYTES = 250L * 1024 * 1024
    private val files = listOf(
        "duration_predictor.int8.onnx", "text_encoder.int8.onnx",
        "vector_estimator.int8.onnx", "vocoder.int8.onnx",
        "tts.json", "unicode_indexer.bin", "voice.bin"
    )
    private fun root(c: Context) = File(c.applicationContext.filesDir, "supertonic3")
    fun modelDirectory(c: Context): File? = root(c).takeIf { d -> files.all { File(d, it).isFile } }
    fun isInstalled(c: Context) = modelDirectory(c) != null

    suspend fun install(c: Context, progress: (Int) -> Unit): File = withContext(Dispatchers.IO) {
        modelDirectory(c)?.let { return@withContext it }
        val dir = root(c).apply { mkdirs() }
        val part = File(dir, "model.zip.part")
        val conn = (URL(URL_MODEL).openConnection() as HttpURLConnection).apply {
            connectTimeout = 20000; readTimeout = 60000; instanceFollowRedirects = true
        }
        try {
            conn.connect()
            check(conn.responseCode in 200..299) { "Unduhan gagal: HTTP ${conn.responseCode}" }
            val total = conn.contentLengthLong
            check(total in 1..MAX_BYTES) { "Ukuran model tidak sesuai." }
            conn.inputStream.use { input ->
                FileOutputStream(part).use { output ->
                    val buf = ByteArray(65536); var done = 0L
                    while (true) {
                        val n = input.read(buf); if (n < 0) break
                        done += n; check(done <= MAX_BYTES) { "Ukuran unduhan melewati batas." }
                        output.write(buf, 0, n); progress((done * 100 / total).toInt())
                    }
                }
            }
        } finally { conn.disconnect() }
        val md = MessageDigest.getInstance("SHA-256")
        part.inputStream().use { input ->
            val b = ByteArray(65536); while (true) { val n=input.read(b); if(n<0) break; md.update(b,0,n) }
        }
        val hash = md.digest().joinToString("") { "%02x".format(it) }
        check(hash == SHA256) { "Verifikasi model gagal (SHA-256)." }
        val staging = File(dir, "staging").apply { deleteRecursively(); mkdirs() }
        try {
            ZipInputStream(BufferedInputStream(part.inputStream())).use { zip ->
                val buf = ByteArray(65536)
                while (true) {
                    val e = zip.nextEntry ?: break
                    val out = File(staging, e.name)
                    check(out.canonicalPath.startsWith(staging.canonicalPath + File.separator)) { "Arsip model tidak valid." }
                    if (e.isDirectory) out.mkdirs() else {
                        out.parentFile?.mkdirs()
                        out.outputStream().use { stream -> while (true) { val n=zip.read(buf); if(n<0) break; stream.write(buf,0,n) } }
                    }
                    zip.closeEntry()
                }
            }
            val found = files.all { wanted -> staging.walkTopDown().any { it.isFile && it.name == wanted } }
            check(found) { "Berkas model tidak lengkap." }
            files.forEach { wanted ->
                val source = staging.walkTopDown().first { it.isFile && it.name == wanted }
                source.copyTo(File(dir, wanted), overwrite = true)
            }
            check(modelDirectory(c) != null) { "Pemasangan model gagal." }
            dir
        } finally { staging.deleteRecursively(); part.delete() }
    }
}

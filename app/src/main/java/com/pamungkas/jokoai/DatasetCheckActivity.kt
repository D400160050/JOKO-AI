package com.pamungkas.jokoai

import android.app.Activity
import android.content.Intent
import android.net.Uri
import android.os.Bundle
import android.provider.OpenableColumns
import android.widget.Button
import android.widget.LinearLayout
import android.widget.ScrollView
import android.widget.TextView
import java.io.BufferedInputStream
import java.io.InputStream
import java.util.Locale

class DatasetCheckActivity : Activity() {
    private lateinit var report: TextView
    private val positive = linkedMapOf<String, String>()
    private val negative = linkedMapOf<String, String>()
    private var choosingPositive = true

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        val root = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            setPadding(20, 18, 20, 18)
            setBackgroundColor(0xFF130D27.toInt())
        }
        root.addView(TextView(this).apply {
            text = "💜 Pemeriksa Dataset Hai JOKO"
            textSize = 22f
            setTextColor(0xFFFFFFFF.toInt())
        })
        root.addView(TextView(this).apply {
            text = "Pilih 20 rekaman positif (ucapan Hai JOKO) dan 20 rekaman negatif (ucapan biasa tanpa kata pemicu). Pemeriksaan lokal; audio tidak diunggah."
            textSize = 14f
            setTextColor(0xFFD8CCF5.toInt())
        })
        root.addView(Button(this).apply {
            text = "Pilih WAV POSITIF"
            setOnClickListener { choosingPositive = true; openPicker() }
        })
        root.addView(Button(this).apply {
            text = "Pilih WAV NEGATIF"
            setOnClickListener { choosingPositive = false; openPicker() }
        })
        root.addView(Button(this).apply {
            text = "Kosongkan pilihan"
            setOnClickListener { positive.clear(); negative.clear(); render() }
        })
        report = TextView(this).apply {
            textSize = 13f
            setTextColor(0xFFFFFFFF.toInt())
            setPadding(0, 12, 0, 12)
        }
        root.addView(ScrollView(this).apply { addView(report) }, LinearLayout.LayoutParams(-1, 0, 1f))
        root.addView(Button(this).apply { text = "Kembali"; setOnClickListener { finish() } })
        setContentView(root)
        render()
    }

    private fun openPicker() {
        val intent = Intent(Intent.ACTION_OPEN_DOCUMENT).apply {
            addCategory(Intent.CATEGORY_OPENABLE)
            type = "audio/*"
            putExtra(Intent.EXTRA_ALLOW_MULTIPLE, true)
        }
        startActivityForResult(intent, if (choosingPositive) 301 else 302)
    }

    @Deprecated("Deprecated in Android")
    override fun onActivityResult(requestCode: Int, resultCode: Int, data: Intent?) {
        super.onActivityResult(requestCode, resultCode, data)
        if (resultCode != RESULT_OK || data == null) return
        val target = when (requestCode) {
            301 -> positive
            302 -> negative
            else -> return
        }
        val selected = linkedSetOf<Uri>()
        data.data?.let { selected.add(it) }
        data.clipData?.let { clip ->
            for (i in 0 until clip.itemCount) selected.add(clip.getItemAt(i).uri)
        }
        selected.forEach { uri -> target[uri.toString()] = inspect(uri, displayName(uri)) }
        render()
    }

    private fun displayName(uri: Uri): String = try {
        contentResolver.query(uri, arrayOf(OpenableColumns.DISPLAY_NAME), null, null, null)?.use { cursor ->
            if (cursor.moveToFirst()) cursor.getString(0) ?: "audio" else "audio"
        } ?: "audio"
    } catch (_: Exception) { "audio" }

    private data class Wav(val format: Int, val channels: Int, val rate: Long, val bits: Int, val byteRate: Long, val dataSize: Long)

    private fun inspect(uri: Uri, name: String): String = try {
        val wav = contentResolver.openInputStream(uri)?.use { parseWav(it) }
            ?: throw IllegalArgumentException("tidak dapat dibaca")
        val seconds = if (wav.byteRate > 0) wav.dataSize.toDouble() / wav.byteRate else 0.0
        val valid = wav.format == 1 && wav.channels == 1 && wav.rate == 16000L && wav.bits == 16 && seconds > 0
        val status = if (valid) "LOLOS" else "FORMAT TIDAK SESUAI"
        String.format(Locale.US, "%s — %s | %d kanal | %d Hz | %d-bit | %.2f detik",
            name, status, wav.channels, wav.rate, wav.bits, seconds)
    } catch (e: Exception) {
        name + " — GAGAL: " + (e.message ?: "WAV tidak valid")
    }

    private fun parseWav(stream: InputStream): Wav {
        val input = BufferedInputStream(stream)
        val header = ByteArray(12)
        readExact(input, header)
        if (String(header, 0, 4, Charsets.US_ASCII) != "RIFF" || String(header, 8, 4, Charsets.US_ASCII) != "WAVE")
            throw IllegalArgumentException("bukan RIFF/WAVE")
        var format = -1
        var channels = 0
        var rate = 0L
        var bits = 0
        var byteRate = 0L
        var dataSize = -1L
        while (format < 0 || dataSize < 0) {
            val chunk = ByteArray(8)
            val first = input.read()
            if (first < 0) break
            chunk[0] = first.toByte()
            readExact(input, chunk, 1, 7)
            val id = String(chunk, 0, 4, Charsets.US_ASCII)
            val size = u32(chunk, 4)
            if (id == "fmt ") {
                if (size < 16) throw IllegalArgumentException("fmt chunk terlalu pendek")
                val fmt = ByteArray(16)
                readExact(input, fmt)
                format = u16(fmt, 0)
                channels = u16(fmt, 2)
                rate = u32(fmt, 4)
                byteRate = u32(fmt, 8)
                bits = u16(fmt, 14)
                skipExact(input, size - 16 + size % 2)
            } else if (id == "data") {
                dataSize = size
                skipExact(input, size + size % 2)
            } else {
                skipExact(input, size + size % 2)
            }
        }
        if (format < 0 || dataSize < 0) throw IllegalArgumentException("fmt/data chunk tidak ditemukan")
        return Wav(format, channels, rate, bits, byteRate, dataSize)
    }

    private fun readExact(input: InputStream, bytes: ByteArray, offset: Int = 0, length: Int = bytes.size) {
        var count = 0
        while (count < length) {
            val n = input.read(bytes, offset + count, length - count)
            if (n < 0) throw IllegalArgumentException("file terpotong")
            count += n
        }
    }

    private fun u16(b: ByteArray, i: Int): Int = (b[i].toInt() and 255) or ((b[i + 1].toInt() and 255) shl 8)
    private fun u32(b: ByteArray, i: Int): Long =
        (b[i].toLong() and 255) or ((b[i + 1].toLong() and 255) shl 8) or
        ((b[i + 2].toLong() and 255) shl 16) or ((b[i + 3].toLong() and 255) shl 24)

    private fun skipExact(input: InputStream, amount: Long) {
        var left = amount
        while (left > 0) {
            val n = input.skip(left)
            if (n > 0) left -= n else {
                if (input.read() < 0) throw IllegalArgumentException("chunk WAV terpotong")
                left--
            }
        }
    }

    private fun render() {
        if (!::report.isInitialized) return
        val goodP = positive.values.count { it.contains("— LOLOS") }
        val goodN = negative.values.count { it.contains("— LOLOS") }
        val lines = mutableListOf(
            "RINGKASAN DATASET",
            "Positif: " + positive.size + "/20 dipilih, " + goodP + " lolos",
            "Negatif: " + negative.size + "/20 dipilih, " + goodN + " lolos",
            "",
            "Syarat format: WAV PCM, mono, 16 kHz, 16-bit.",
            "",
            "FILE POSITIF"
        )
        lines.addAll(if (positive.isEmpty()) listOf("Belum ada file.") else positive.values)
        lines.addAll(listOf("", "FILE NEGATIF"))
        lines.addAll(if (negative.isEmpty()) listOf("Belum ada file.") else negative.values)
        lines.add("")
        lines.add(if (positive.size == 20 && negative.size == 20 && goodP == 20 && goodN == 20)
            "20 + 20 file memenuhi pemeriksaan format. Label rekaman tetap perlu diverifikasi dengan mendengarkan."
        else "Target belum terpenuhi: 20 file positif dan 20 file negatif yang lolos format.")
        report.text = lines.joinToString("\n")
    }
}

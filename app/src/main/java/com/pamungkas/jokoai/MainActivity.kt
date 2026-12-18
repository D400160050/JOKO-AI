package com.pamungkas.jokoai

import android.app.Activity
import android.app.AlertDialog
import android.content.Intent
import android.net.Uri
import android.os.Bundle
import android.os.Build
import android.provider.Settings
import android.database.Cursor
import android.provider.OpenableColumns
import android.speech.RecognizerIntent
import android.speech.tts.TextToSpeech
import android.speech.tts.UtteranceProgressListener
import android.view.View
import android.media.AudioAttributes
import android.media.AudioFormat
import android.media.AudioTrack
import android.widget.*
import org.json.JSONArray
import org.json.JSONObject
import java.net.HttpURLConnection
import java.net.SocketTimeoutException
import java.net.UnknownHostException
import java.net.URL
import java.util.Locale
import kotlin.concurrent.thread

class MainActivity : Activity(), TextToSpeech.OnInitListener {
    private lateinit var chat: LinearLayout
    private lateinit var chatScroll: ScrollView
    private lateinit var input: EditText
    private lateinit var sendButton: Button
    private lateinit var speechButton: Button
    private lateinit var tts: TextToSpeech
    private lateinit var neuralTts: LocalNeuralTts
    @Volatile private var supertonicEngine: SupertonicVoiceEngine? = null
    @Volatile private var testAudioTrack: AudioTrack? = null
    @Volatile private var conversationAudioTrack: AudioTrack? = null
    private val prefs by lazy { getSharedPreferences("joko", MODE_PRIVATE) }
    private var voiceOn = true
    private var chatOn = true
    private var requestInProgress = false
    private var mainCharacterRenderer: CharacterRenderer? = null
    private lateinit var wakeStatusView: TextView
    private val positiveDatasetUris = mutableListOf<Uri>()
    private val negativeDatasetUris = mutableListOf<Uri>()
    private lateinit var datasetStatusView: TextView

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        tts = TextToSpeech(this, this)
        neuralTts = LocalNeuralTts(this)
        voiceOn = prefs.getBoolean("voice", true)
        chatOn = prefs.getBoolean("text", true)
        buildUi()
        requestNotificationPermissionIfNeeded()
        restoreHistory()
        if (chat.childCount == 0) addBubble("JOKO-CHAN: Halo! Aku JOKO. Masukkan Gemini API key melalui Pengaturan untuk mulai ngobrol.")
    }

    private fun buildUi() {
        val base = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            setPadding(18, 16, 18, 14)
            setBackgroundColor(0xFF130D27.toInt())
        }
        base.addView(TextView(this).apply {
            text = "💜 JOKO AI  •  JOKO-CHAN"; textSize = 23f
            setTextColor(0xFFFFFFFF.toInt())
        })
        base.addView(TextView(this).apply {
            text = "Asisten pribadi • Versi 0.2"; textSize = 13f
            setTextColor(0xFFBDA8FF.toInt())
        })
        val character = ImageView(this).apply {
            setImageResource(R.drawable.joko_character)
            scaleType = ImageView.ScaleType.FIT_CENTER
            contentDescription = "Karakter JOKO-CHAN"
        }
        base.addView(character, LinearLayout.LayoutParams(-1, 0, 2f))
        mainCharacterRenderer = ImageCharacterRenderer().also { it.attach(character) }

        val controls = LinearLayout(this).apply { orientation = LinearLayout.HORIZONTAL }
        val voiceButton = Button(this).apply {
            text = if (voiceOn) "Voice: ON" else "Voice: OFF"
            setOnClickListener {
                voiceOn = !voiceOn
                prefs.edit().putBoolean("voice", voiceOn).apply()
                text = if (voiceOn) "Voice: ON" else "Voice: OFF"
                if (!voiceOn) {
                    tts.stop()
                    if (::neuralTts.isInitialized) neuralTts.stop()
                    stopSupertonicPlayback()
                    setCharacterState(CharacterState.IDLE)
                }
            }
        }
        val chatButton = Button(this).apply {
            text = if (chatOn) "Chat: ON" else "Chat: OFF"
            setOnClickListener {
                chatOn = !chatOn
                prefs.edit().putBoolean("text", chatOn).apply()
                text = if (chatOn) "Chat: ON" else "Chat: OFF"
                updateChatVisibility()
            }
        }
        controls.addView(voiceButton, LinearLayout.LayoutParams(0, -2, 1f))
        controls.addView(chatButton, LinearLayout.LayoutParams(0, -2, 1f))
        controls.addView(Button(this).apply { text = "Pengaturan"; setOnClickListener { settingsDialog() } }, LinearLayout.LayoutParams(0, -2, 1f))
        base.addView(controls)
        base.addView(Button(this).apply {
            text = "🎧 Tes Suara JOKO (F1–F5 / M1–M5)"
            setOnClickListener { showSupertonicVoiceTest() }
        })

        wakeStatusView = TextView(this).apply {
            text = "Hai JOKO: nonaktif"
            textSize = 13f
            setTextColor(0xFFBDA8FF.toInt())
            setPadding(4, 8, 4, 4)
        }
        base.addView(wakeStatusView)
        val wakeControls = LinearLayout(this).apply { orientation = LinearLayout.HORIZONTAL }
        wakeControls.addView(Button(this).apply {
            text = "Aktifkan Hai JOKO"
            setOnClickListener { requestWakeWordPermissionAndStart() }
        }, LinearLayout.LayoutParams(0, -2, 1f))
        wakeControls.addView(Button(this).apply {
            text = "Jeda"
            setOnClickListener { sendWakeWordCommand(WakeWordService.ACTION_PAUSE) }
        }, LinearLayout.LayoutParams(0, -2, 1f))
        wakeControls.addView(Button(this).apply {
            text = "Berhenti"
            setOnClickListener { sendWakeWordCommand(WakeWordService.ACTION_STOP) }
        }, LinearLayout.LayoutParams(0, -2, 1f))
        base.addView(wakeControls)

        base.addView(TextView(this).apply {
            text = "Pemeriksaan Dataset Hai JOKO"
            textSize = 17f
            setTextColor(0xFFFFFFFF.toInt())
            setPadding(2, 12, 2, 4)
        })
        val datasetButtons = LinearLayout(this).apply { orientation = LinearLayout.HORIZONTAL }
        datasetButtons.addView(Button(this).apply {
            text = "Pilih WAV Positif"
            setOnClickListener { chooseDatasetFiles(81) }
        }, LinearLayout.LayoutParams(0, -2, 1f))
        datasetButtons.addView(Button(this).apply {
            text = "Pilih WAV Negatif"
            setOnClickListener { chooseDatasetFiles(82) }
        }, LinearLayout.LayoutParams(0, -2, 1f))
        base.addView(datasetButtons)
        base.addView(Button(this).apply {
            text = "Periksa Dataset"
            setOnClickListener { validateSelectedDatasets() }
        })
        datasetStatusView = TextView(this).apply {
            text = "Pilih file WAV positif dan negatif dari File Manager."
            textSize = 12f
            setTextColor(0xFFBDA8FF.toInt())
            setPadding(4, 4, 4, 10)
        }
        base.addView(datasetStatusView)

        chat = LinearLayout(this).apply { orientation = LinearLayout.VERTICAL }
        chatScroll = ScrollView(this).apply { addView(chat) }
        base.addView(chatScroll, LinearLayout.LayoutParams(-1, 0, 1f))
        input = EditText(this).apply {
            hint = "Ketik pesan ke JOKO..."
            setTextColor(0xFFFFFFFF.toInt()); setHintTextColor(0xFFBDA8FF.toInt())
            setBackgroundColor(0xFF30234C.toInt())
        }
        base.addView(input)
        val actions = LinearLayout(this).apply { orientation = LinearLayout.HORIZONTAL }
        sendButton = Button(this).apply { text = "Kirim"; setOnClickListener { sendMessage() } }
        speechButton = Button(this).apply { text = "🎙 Bicara"; setOnClickListener { startSpeech() } }
        actions.addView(sendButton, LinearLayout.LayoutParams(0, -2, 1f))
        actions.addView(speechButton, LinearLayout.LayoutParams(0, -2, 1f))
        base.addView(actions)
        base.addView(Button(this).apply { text = "Tampilkan JOKO mengambang"; setOnClickListener { startCompanion() } })
        base.addView(Button(this).apply {
            text = "Panduan POCO F7 / HyperOS"
            setOnClickListener { pocoF7Guide() }
        })
        setContentView(base)
        updateChatVisibility()
        refreshWakeWordStatus()
    }


    private fun chooseDatasetFiles(requestCode: Int) {
        val picker = Intent(Intent.ACTION_OPEN_DOCUMENT).apply {
            addCategory(Intent.CATEGORY_OPENABLE)
            type = "audio/wav"
            putExtra(Intent.EXTRA_ALLOW_MULTIPLE, true)
        }
        startActivityForResult(picker, requestCode)
    }

    private fun validateSelectedDatasets() {
        if (positiveDatasetUris.isEmpty() || negativeDatasetUris.isEmpty()) {
            datasetStatusView.text = "Pilih file WAV positif dan negatif terlebih dahulu."
            return
        }
        datasetStatusView.text = "Memeriksa file secara lokal..."
        thread(name = "joko-dataset-validation") {
            val positive = positiveDatasetUris.map { inspectWav(it) }
            val negative = negativeDatasetUris.map { inspectWav(it) }
            val all = positive + negative
            val report = StringBuilder()
            report.append("HASIL PEMERIKSAAN DATASET\n")
            report.append("Positif: " + positive.size + " file, lolos " + positive.count { it.ok } + "\n")
            report.append("Negatif: " + negative.size + " file, lolos " + negative.count { it.ok } + "\n")
            report.append("Total lolos: " + all.count { it.ok } + "/" + all.size + "\n\n")
            all.forEach { item -> report.append((if (item.ok) "OK" else "CEK") + " • " + item.name + ": " + item.message + "\n") }
            report.append("\nPemeriksaan ini hanya mengecek format dan sinyal dasar, bukan isi ucapan atau akurasi model.")
            runOnUiThread { datasetStatusView.text = report.toString() }
        }
    }

    private data class WavInspection(val name: String, val ok: Boolean, val message: String)

    private fun inspectWav(uri: Uri): WavInspection {
        val name = queryDisplayName(uri)
        return try {
            val bytes = contentResolver.openInputStream(uri)?.use { it.readBytes() }
                ?: return WavInspection(name, false, "file tidak dapat dibaca")
            if (bytes.size < 44 || String(bytes, 0, 4, Charsets.US_ASCII) != "RIFF" ||
                String(bytes, 8, 4, Charsets.US_ASCII) != "WAVE") {
                return WavInspection(name, false, "bukan WAV RIFF yang valid")
            }
            fun u16(p: Int): Int = (bytes[p].toInt() and 255) or ((bytes[p + 1].toInt() and 255) shl 8)
            fun u32(p: Int): Long = u16(p).toLong() or (u16(p + 2).toLong() shl 16)
            var p = 12
            var format = -1
            var channels = 0
            var rate = 0L
            var bits = 0
            var dataStart = -1
            var dataSize = 0L
            var byteRate = 0L
            while (p + 8 <= bytes.size) {
                val chunk = String(bytes, p, 4, Charsets.US_ASCII)
                val size = u32(p + 4)
                val start = p + 8
                if (size > Int.MAX_VALUE || start.toLong() + size > bytes.size) break
                if (chunk == "fmt " && size >= 16) {
                    format = u16(start)
                    channels = u16(start + 2)
                    rate = u32(start + 4)
                    byteRate = u32(start + 8)
                    bits = u16(start + 14)
                } else if (chunk == "data") {
                    dataStart = start
                    dataSize = size
                    break
                }
                p = start + size.toInt() + (size.toInt() and 1)
            }
            if (format != 1 || dataStart < 0 || byteRate <= 0) return WavInspection(name, false, "PCM WAV tidak valid")
            val duration = dataSize.toDouble() / byteRate.toDouble()
            val issues = mutableListOf<String>()
            if (channels != 1) issues.add(channels.toString() + " channel, harus mono")
            if (rate != 16000L) issues.add(rate.toString() + " Hz, harus 16000 Hz")
            if (bits != 16) issues.add(bits.toString() + "-bit, harus 16-bit PCM")
            if (duration < 0.25 || duration > 8.0) issues.add("durasi " + String.format(Locale.US, "%.2f", duration) + "s di luar 0,25–8s")
            if (bits == 16 && dataSize >= 2) {
                var sum = 0.0
                var count = 0
                var clipped = 0
                var q = dataStart
                val end = (dataStart.toLong() + dataSize).coerceAtMost(bytes.size.toLong()).toInt()
                while (q + 1 < end) {
                    val sample = ((bytes[q].toInt() and 255) or (bytes[q + 1].toInt() shl 8)).toShort().toInt()
                    sum += sample.toDouble() * sample.toDouble()
                    if (kotlin.math.abs(sample) >= 32760) clipped++
                    count++
                    q += 2
                }
                if (count > 0 && kotlin.math.sqrt(sum / count) < 80.0) issues.add("audio terlalu pelan atau senyap")
                if (count > 0 && clipped.toDouble() / count > 0.01) issues.add("kemungkinan clipping")
            }
            val detail = rate.toString() + "Hz • " + channels + "ch • " + bits + "-bit • " + String.format(Locale.US, "%.2f", duration) + "s"
            WavInspection(name, issues.isEmpty(), detail + if (issues.isEmpty()) " • lolos" else " • " + issues.joinToString("; "))
        } catch (e: Exception) {
            WavInspection(name, false, "gagal dibaca: " + (e.localizedMessage ?: e.javaClass.simpleName))
        }
    }

    private fun queryDisplayName(uri: Uri): String {
        var cursor: Cursor? = null
        return try {
            cursor = contentResolver.query(uri, arrayOf(OpenableColumns.DISPLAY_NAME), null, null, null)
            if (cursor != null && cursor.moveToFirst()) cursor.getString(0) ?: "file.wav" else "file.wav"
        } catch (_: Exception) {
            "file.wav"
        } finally {
            cursor?.close()
        }
    }

    private fun showSupertonicVoiceTest() {
        val layout = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            setPadding(28, 12, 28, 8)
        }
        val status = TextView(this).apply {
            text = if (SupertonicModelManager.isInstalled(this@MainActivity))
                "Model Supertonic 3 sudah terpasang." else
                "Model suara perlu diunduh sekali (sekitar 120 MB). Setelah itu sintesis dapat berjalan offline."
            setTextColor(0xFF33264F.toInt())
            textSize = 14f
        }
        val progress = ProgressBar(this, null, android.R.attr.progressBarStyleHorizontal).apply {
            max = 100
            progress = if (SupertonicModelManager.isInstalled(this@MainActivity)) 100 else 0
        }
        val presets = Spinner(this).apply {
            adapter = ArrayAdapter(this@MainActivity, android.R.layout.simple_spinner_dropdown_item,
                listOf("F1 • Anime ceria (rekomendasi)", "F2 • Perempuan lembut", "F3 • Perempuan 3", "F4 • Perempuan 4", "F5 • Perempuan 5", "M1 • Laki-laki 1", "M2 • Laki-laki 2", "M3 • Laki-laki 3", "M4 • Laki-laki 4", "M5 • Laki-laki 5"))
        }
        val style = Spinner(this).apply {
            adapter = ArrayAdapter(this@MainActivity, android.R.layout.simple_spinner_dropdown_item,
                listOf("Anime kawaii • ceria (contoh F1)", "Lembut natural • kalem (contoh F2)"))
        }
        val phrase = EditText(this).apply {
            setText("Halo! Aku JOKO-CHAN. Senang sekali bisa ngobrol denganmu!")
            setTextColor(0xFF241A35.toInt())
            minLines = 2
        }
        layout.addView(status)
        layout.addView(progress)
        layout.addView(TextView(this).apply { text = "Pilih preset suara:"; setTextColor(0xFF241A35.toInt()) })
        layout.addView(presets)
        layout.addView(TextView(this).apply { text = "Coba dua gaya suara perempuan:"; setTextColor(0xFF241A35.toInt()) })
        layout.addView(style)
        layout.addView(TextView(this).apply { text = "Anime kawaii memakai contoh F1 dengan tempo sedikit lebih cepat; Lembut natural memakai contoh F2 dengan tempo sedikit lebih pelan."; setTextColor(0xFF5A5068.toInt()); textSize = 12f })
        layout.addView(TextView(this).apply { text = "Kalimat uji Bahasa Indonesia:"; setTextColor(0xFF241A35.toInt()) })
        layout.addView(phrase)
        val dialog = AlertDialog.Builder(this)
            .setTitle("Tes Suara JOKO-CHAN")
            .setView(layout)
            .setNegativeButton("Tutup", null)
            .setNeutralButton("Unduh model", null)
            .setPositiveButton("Putar suara", null)
            .create()
        dialog.setOnShowListener {
            dialog.getButton(AlertDialog.BUTTON_NEUTRAL).setOnClickListener {
                status.text = "Mengunduh model suara..."
                dialog.getButton(AlertDialog.BUTTON_NEUTRAL).isEnabled = false
                thread(name = "joko-model-download") {
                    try {
                        SupertonicModelManager.install(this@MainActivity) { value ->
                            runOnUiThread { progress.progress = value; status.text = "Mengunduh model suara: $value%" }
                        }
                        runOnUiThread {
                            status.text = "Model berhasil dipasang. Sekarang pilih F1–F5 dan tekan Putar suara."
                            progress.progress = 100
                            dialog.getButton(AlertDialog.BUTTON_NEUTRAL).isEnabled = true
                        }
                    } catch (e: Exception) {
                        runOnUiThread {
                            status.text = "Unduhan gagal: ${e.localizedMessage ?: "coba lagi"}"
                            dialog.getButton(AlertDialog.BUTTON_NEUTRAL).isEnabled = true
                        }
                    }
                }
            }
            dialog.getButton(AlertDialog.BUTTON_POSITIVE).setOnClickListener {
                val selectedPreset = presets.selectedItemPosition
                // Hasil uji perangkat: sid 0–4 = F1–F5, sid 5–9 = M1–M5.
                // UI menampilkan F1–F5 pada indeks 0–4, lalu M1–M5 pada indeks 5–9.
                val isFemalePreset = selectedPreset < 5
                val selectedStyle = style.selectedItemPosition
                // Demo dua karakter: kawaii menggunakan F1, natural menggunakan F2.
                // Profil laki-laki tetap mengikuti preset yang dipilih.
                val selectedSpeakerId = if (isFemalePreset) selectedStyle else selectedPreset
                val selectedSpeed = if (isFemalePreset && selectedStyle == 0) 1.06f else if (isFemalePreset) 0.96f else 1.0f
                val selectedVoiceLabel = if (isFemalePreset) {
                    if (selectedStyle == 0) "Anime kawaii (F1)" else "Lembut natural (F2)"
                } else "M${selectedPreset - 4}"
                val textToSpeak = phrase.text.toString().trim()
                if (!SupertonicModelManager.isInstalled(this@MainActivity)) {
                    status.text = "Unduh model terlebih dahulu."
                    return@setOnClickListener
                }
                if (textToSpeak.isBlank()) {
                    status.text = "Masukkan kalimat uji terlebih dahulu."
                    return@setOnClickListener
                }
                status.text = "Menyiapkan mesin suara..."
                dialog.getButton(AlertDialog.BUTTON_POSITIVE).isEnabled = false
                thread(name = "joko-supertonic-synthesis") {
                    try {
                        val engine = supertonicEngine ?: SupertonicVoiceEngine(this@MainActivity).also { supertonicEngine = it }
                        runOnUiThread { status.text = "Memuat model Supertonic..." }
                        check(engine.ensureLoaded()) { "Model suara belum siap." }
                        val speakerCount = engine.numSpeakers
                        check(speakerCount >= 10) {
                            "Model harus menyediakan 10 speaker (M1–M5 dan F1–F5), tetapi terdeteksi $speakerCount."
                        }
                        check(selectedSpeakerId in 0 until speakerCount) {
                            "Preset $selectedVoiceLabel / speaker ID $selectedSpeakerId tidak tersedia. Jumlah suara model: $speakerCount."
                        }
                        runOnUiThread { status.text = "Membuat suara $selectedVoiceLabel (speaker ID $selectedSpeakerId)..." }
                        val audio = engine.synth(textToSpeak, selectedSpeakerId, speed = selectedSpeed)
                            ?: error("Sintesis tidak menghasilkan audio.")
                        check(audio.sampleRate > 0 && audio.samples.isNotEmpty()) { "Hasil audio kosong atau formatnya tidak valid." }

                        runOnUiThread { status.text = "Menyiapkan pemutaran audio..." }
                        val pcm16 = ShortArray(audio.samples.size) { index ->
                            (audio.samples[index].coerceIn(-1f, 1f) * 32767f).toInt().toShort()
                        }
                        val minBuffer = AudioTrack.getMinBufferSize(
                            audio.sampleRate, AudioFormat.CHANNEL_OUT_MONO, AudioFormat.ENCODING_PCM_16BIT
                        )
                        check(minBuffer > 0) {
                            "Format audio tidak didukung oleh perangkat (kode $minBuffer, undefined Hz)."
                        }
                        val track = AudioTrack.Builder()
                            .setAudioAttributes(AudioAttributes.Builder()
                                .setUsage(AudioAttributes.USAGE_MEDIA)
                                .setContentType(AudioAttributes.CONTENT_TYPE_SPEECH).build())
                            .setAudioFormat(AudioFormat.Builder()
                                .setSampleRate(audio.sampleRate)
                                .setChannelMask(AudioFormat.CHANNEL_OUT_MONO)
                                .setEncoding(AudioFormat.ENCODING_PCM_16BIT).build())
                            // MODE_STREAM lebih cocok untuk buffer hasil TTS yang besar daripada MODE_STATIC.
                            .setBufferSizeInBytes(maxOf(minBuffer * 2, 8192))
                            .setTransferMode(AudioTrack.MODE_STREAM)
                            .build()
                        check(track.state == AudioTrack.STATE_INITIALIZED) {
                            val state = track.state
                            track.release()
                            "AudioTrack gagal diinisialisasi (state=$state, undefined Hz)."
                        }
                        testAudioTrack?.let { oldTrack ->
                            try { oldTrack.pause(); oldTrack.flush(); oldTrack.release() } catch (_: Exception) { }
                        }
                        testAudioTrack = track
                        track.play()
                        var offset = 0
                        while (offset < pcm16.size) {
                            val written = track.write(
                                pcm16, offset, pcm16.size - offset, AudioTrack.WRITE_BLOCKING
                            )
                            check(written > 0) { "Pemutaran audio terhenti saat mengirim data (kode $written)." }
                            offset += written
                        }
                        runOnUiThread {
                            status.text = "Suara $selectedVoiceLabel (speaker ID $selectedSpeakerId) sedang diputar."
                            dialog.getButton(AlertDialog.BUTTON_POSITIVE).isEnabled = true
                        }
                    } catch (e: Exception) {
                        runOnUiThread {
                            status.text = "Tes suara gagal: ${e.localizedMessage ?: e.javaClass.simpleName}"
                            dialog.getButton(AlertDialog.BUTTON_POSITIVE).isEnabled = true
                        }
                    }
                }
            }
        }
        dialog.setOnDismissListener {
            testAudioTrack?.let { it.pause(); it.flush(); it.release() }
            testAudioTrack = null
        }
        dialog.show()
    }

    private fun requestWakeWordPermissionAndStart() {
        if (checkSelfPermission(android.Manifest.permission.RECORD_AUDIO) != android.content.pm.PackageManager.PERMISSION_GRANTED) {
            requestPermissions(arrayOf(android.Manifest.permission.RECORD_AUDIO), 92)
            return
        }
        startWakeWordService()
    }

    private fun startWakeWordService() {
        val intent = Intent(this, WakeWordService::class.java).setAction(WakeWordService.ACTION_START)
        try {
            if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O) startForegroundService(intent) else startService(intent)
            wakeStatusView.text = "Hai JOKO: menyiapkan layanan..."
        } catch (error: Exception) {
            wakeStatusView.text = "Hai JOKO: tidak dapat dimulai (${error.localizedMessage ?: "kesalahan"})"
        }
    }

    private fun sendWakeWordCommand(action: String) {
        try {
            startService(Intent(this, WakeWordService::class.java).setAction(action))
            refreshWakeWordStatus()
        } catch (error: Exception) {
            wakeStatusView.text = "Hai JOKO: ${error.localizedMessage ?: "layanan tidak tersedia"}"
        }
    }

    private fun refreshWakeWordStatus() {
        if (!::wakeStatusView.isInitialized) return
        val status = prefs.getString(WakeWordService.KEY_STATUS, WakeWordStatus.STOPPED.name)
        wakeStatusView.text = when (status) {
            WakeWordStatus.STARTING.name -> "Hai JOKO: menyiapkan • belum terverifikasi aktif"
            WakeWordStatus.LISTENING.name -> "Hai JOKO: AKTIF • mendengarkan secara lokal"
            WakeWordStatus.PAUSED.name -> "Hai JOKO: dijeda"
            WakeWordStatus.DETECTED.name -> "Hai JOKO: terdeteksi • buka aplikasi untuk bicara"
            WakeWordStatus.PERMISSION_REQUIRED.name -> "Hai JOKO: izin mikrofon diperlukan"
            WakeWordStatus.MODEL_MISSING.name -> "Hai JOKO: model suara belum tersedia"
            WakeWordStatus.ERROR.name -> "Hai JOKO: terjadi kesalahan"
            else -> "Hai JOKO: nonaktif"
        }
    }

    override fun onResume() {
        super.onResume()
        refreshWakeWordStatus()
    }

    override fun onRequestPermissionsResult(requestCode: Int, permissions: Array<out String>, grantResults: IntArray) {
        super.onRequestPermissionsResult(requestCode, permissions, grantResults)
        if (requestCode == 92) {
            if (grantResults.firstOrNull() == android.content.pm.PackageManager.PERMISSION_GRANTED) startWakeWordService()
            else {
                prefs.edit().putString(WakeWordService.KEY_STATUS, WakeWordStatus.PERMISSION_REQUIRED.name).apply()
                refreshWakeWordStatus()
            }
        }
    }

    private fun updateChatVisibility() {
        val visibility = if (chatOn) View.VISIBLE else View.GONE
        chatScroll.visibility = visibility
        input.visibility = visibility
        sendButton.visibility = visibility
        speechButton.visibility = visibility
    }

    private fun sendMessage() {
        val message = input.text.toString().trim()
        if (message.isEmpty() || requestInProgress) return
        input.setText("")
        addBubble("Kamu: $message")
        askAI(message)
    }

    private fun addBubble(message: String) {
        runOnUiThread {
            val bubble = TextView(this).apply {
                text = message; textSize = 15f; setTextColor(0xFFFFFFFF.toInt())
                setPadding(12, 10, 12, 10)
            }
            chat.addView(bubble)
            persistHistory()
            chatScroll.post { chatScroll.fullScroll(View.FOCUS_DOWN) }
        }
    }

    private fun persistHistory() {
        val history = JSONArray()
        for (i in 0 until chat.childCount) {
            val line = (chat.getChildAt(i) as? TextView)?.text?.toString() ?: continue
            history.put(line)
        }
        prefs.edit().putString("chat_history", history.toString()).apply()
    }

    private fun restoreHistory() {
        val raw = prefs.getString("chat_history", null) ?: return
        try {
            val history = JSONArray(raw)
            for (i in 0 until history.length()) {
                val line = history.optString(i)
                if (line.isNotBlank()) chat.addView(TextView(this).apply {
                    text = line; textSize = 15f; setTextColor(0xFFFFFFFF.toInt())
                    setPadding(12, 10, 12, 10)
                })
            }
        } catch (_: Exception) {
            prefs.edit().remove("chat_history").apply()
        }
    }

    private fun settingsDialog() {
        val box = LinearLayout(this).apply { orientation = LinearLayout.VERTICAL; setPadding(20, 8, 20, 0) }
        val key = EditText(this).apply {
            hint = "Gemini API key"
            inputType = android.text.InputType.TYPE_CLASS_TEXT or android.text.InputType.TYPE_TEXT_VARIATION_PASSWORD
            setText(SecureApiKey.read(this@MainActivity))
        }
        box.addView(key)
        box.addView(TextView(this).apply {
            text = "Masukkan Gemini API key untuk mengaktifkan percakapan. Profil suara dapat diubah kapan saja."
        })
        box.addView(TextView(this).apply { text = "Profil suara JOKO-CHAN (F1–F5 perempuan, M1–M5 laki-laki). Rekomendasi: F1 untuk gaya anime ceria dan ekspresif." })
        val voices = Spinner(this).apply {
            adapter = ArrayAdapter(this@MainActivity, android.R.layout.simple_spinner_dropdown_item,
                listOf("F1 • Perempuan 1", "F2 • Perempuan 2", "F3 • Perempuan 3", "F4 • Perempuan 4", "F5 • Perempuan 5",
                "M1 • Laki-laki 1", "M2 • Laki-laki 2", "M3 • Laki-laki 3", "M4 • Laki-laki 4", "M5 • Laki-laki 5"))
            setSelection(prefs.getInt("voice_profile", 0).coerceIn(0, 9))
        }
        box.addView(voices)
        val advanced = LinearLayout(this).apply { orientation = LinearLayout.VERTICAL }
        val neuralEnabled = CheckBox(this).apply {
            text = "Gunakan suara neural dari PC (eksperimental)"
            isChecked = prefs.getBoolean("neural_tts_enabled", false)
        }
        advanced.addView(neuralEnabled)
        val neuralUrl = EditText(this).apply {
            hint = "Alamat HTTPS server TTS"
            inputType = android.text.InputType.TYPE_CLASS_TEXT or android.text.InputType.TYPE_TEXT_VARIATION_URI
            setText(prefs.getString("neural_tts_url", "").orEmpty())
        }
        advanced.addView(neuralUrl)
        val neuralToken = EditText(this).apply {
            hint = "Token server TTS"
            inputType = android.text.InputType.TYPE_CLASS_TEXT or android.text.InputType.TYPE_TEXT_VARIATION_PASSWORD
        }
        advanced.addView(neuralToken)
        advanced.addView(TextView(this).apply {
            text = "Opsional. Server harus memakai HTTPS tepercaya. Jika tidak tersedia, JOKO kembali memakai suara HP."
        })
        advanced.visibility = View.GONE
        val advancedToggle = Button(this).apply {
            text = "Pengaturan lanjutan: suara PC"
            setOnClickListener {
                advanced.visibility = if (advanced.visibility == View.VISIBLE) View.GONE else View.VISIBLE
            }
        }
        box.addView(advancedToggle)
        box.addView(advanced)
        AlertDialog.Builder(this).setTitle("Pengaturan JOKO • Gemini & Suara").setView(box)
            .setPositiveButton("Simpan") { _, _ ->
                try {
                    SecureApiKey.write(this, key.text.toString().trim())
                    if (neuralToken.text.isNotBlank()) SecureTtsToken.write(this, neuralToken.text.toString().trim())
                } catch (e: Exception) {
                    Toast.makeText(this, "Gagal menyimpan kunci secara aman: ${e.localizedMessage}", Toast.LENGTH_LONG).show()
                    return@setPositiveButton
                }
                val url = neuralUrl.text.toString().trim().trimEnd('/')
                if (neuralEnabled.isChecked && !url.startsWith("https://", true)) {
                    Toast.makeText(this, "Suara neural hanya menerima alamat HTTPS.", Toast.LENGTH_LONG).show()
                    return@setPositiveButton
                }
                prefs.edit()
                    .putInt("voice_profile", voices.selectedItemPosition.coerceIn(0, 9))
                    .putBoolean("neural_tts_enabled", neuralEnabled.isChecked)
                    .putString("neural_tts_url", url)
                    .apply()
                applyVoice()
                Toast.makeText(this, "Pengaturan disimpan di perangkat ini.", Toast.LENGTH_SHORT).show()
            }.setNegativeButton("Batal", null).show()
    }

    private fun applyVoice() {
        if (!::tts.isInitialized) return
        val profile = prefs.getInt("voice_profile", 0)
        val available = tts.voices?.filter { it.locale.language == "id" } ?: emptyList()
        val chosen = if (profile == 2) null else {
            available.firstOrNull { it.name.contains("female", true) || it.name.contains("woman", true) }
                ?: available.firstOrNull()
        }
        if (chosen != null) tts.voice = chosen else tts.language = Locale("id", "ID")
        when (profile) {
            0 -> { tts.setPitch(1.18f); tts.setSpeechRate(1.04f) }
            1 -> { tts.setPitch(1.04f); tts.setSpeechRate(0.98f) }
            else -> { tts.setPitch(1.0f); tts.setSpeechRate(1.0f) }
        }
    }

    /** Uses the selected Supertonic female preset for normal replies, downloading the model once if needed. */
    private fun speakJoko(text: String) {
        if (!voiceOn || text.isBlank()) return
        thread(name = "joko-supertonic-reply") {
            try {
                if (!SupertonicModelManager.isInstalled(this@MainActivity)) {
                    runOnUiThread { addBubble("JOKO-CHAN: Menyiapkan suara perempuan offline untuk pertama kali...") }
                    SupertonicModelManager.install(this@MainActivity) { }
                }
                val engine = supertonicEngine ?: SupertonicVoiceEngine(this@MainActivity).also { supertonicEngine = it }
                check(engine.ensureLoaded()) { "Model Supertonic belum siap." }
                val profile = prefs.getInt("voice_profile", 0).coerceIn(0, 9)
                // Pemetaan terverifikasi dari hasil uji POCO F7: F1–F5 = sid 0–4, M1–M5 = sid 5–9.
                val speakerId = profile
                check(engine.numSpeakers >= 10) { "Model tidak menyediakan 10 profil suara." }
                // F1 menjadi profil utama JOKO-CHAN: tempo sedikit lebih hidup, tanpa mengubah identitas speaker/model.
                val voiceSpeed = when (profile) { 0 -> 1.06f; 1 -> 0.96f; else -> 1.0f }
                val audio = engine.synth(text, speakerId, speed = voiceSpeed) ?: error("Sintesis suara kosong.")
                check(audio.sampleRate > 0 && audio.samples.isNotEmpty()) { "Data audio tidak valid." }
                val pcm = ShortArray(audio.samples.size) { i ->
                    (audio.samples[i].coerceIn(-1f, 1f) * 32767f).toInt().toShort()
                }
                val minBuffer = AudioTrack.getMinBufferSize(
                    audio.sampleRate, AudioFormat.CHANNEL_OUT_MONO, AudioFormat.ENCODING_PCM_16BIT
                )
                check(minBuffer > 0) { "Format audio tidak didukung ($minBuffer)." }
                val track = AudioTrack.Builder()
                    .setAudioAttributes(AudioAttributes.Builder()
                        .setUsage(AudioAttributes.USAGE_MEDIA)
                        .setContentType(AudioAttributes.CONTENT_TYPE_SPEECH).build())
                    .setAudioFormat(AudioFormat.Builder()
                        .setSampleRate(audio.sampleRate)
                        .setChannelMask(AudioFormat.CHANNEL_OUT_MONO)
                        .setEncoding(AudioFormat.ENCODING_PCM_16BIT).build())
                    .setBufferSizeInBytes(maxOf(minBuffer * 2, 8192))
                    .setTransferMode(AudioTrack.MODE_STREAM)
                    .build()
                check(track.state == AudioTrack.STATE_INITIALIZED) {
                    val state = track.state
                    track.release()
                    "AudioTrack gagal diinisialisasi (state=$state)."
                }
                stopSupertonicPlayback()
                conversationAudioTrack = track
                track.play()
                var offset = 0
                while (offset < pcm.size && voiceOn && conversationAudioTrack === track) {
                    val written = track.write(pcm, offset, pcm.size - offset, AudioTrack.WRITE_BLOCKING)
                    check(written > 0) { "AudioTrack berhenti (kode $written)." }
                    offset += written
                }
                if (offset == pcm.size) {
                    while (voiceOn && conversationAudioTrack === track &&
                        track.playbackHeadPosition.toLong() < pcm.size.toLong()) Thread.sleep(25)
                }
                if (conversationAudioTrack === track) {
                    conversationAudioTrack = null
                    try { track.stop() } catch (_: Exception) { }
                    track.release()
                }
                if (voiceOn) runOnUiThread { setCharacterState(CharacterState.IDLE) }
            } catch (error: Exception) {
                stopSupertonicPlayback()
                if (voiceOn) runOnUiThread {
                    addBubble("JOKO-CHAN: Suara offline belum siap (${error.localizedMessage ?: "kesalahan audio"}). Memakai suara HP sementara.")
                    setCharacterState(CharacterState.SPEAKING)
                    applyVoice()
                    tts.speak(text, TextToSpeech.QUEUE_FLUSH, null, "joko-answer-fallback")
                }
            }
        }
    }

    private fun stopSupertonicPlayback() {
        val track = conversationAudioTrack
        conversationAudioTrack = null
        if (track != null) {
            try { track.pause() } catch (_: Exception) { }
            try { track.flush() } catch (_: Exception) { }
            try { track.release() } catch (_: Exception) { }
        }
    }

    private fun askAI(prompt: String) {
        // Jawab pertanyaan waktu dari jam sistem perangkat, bukan dari model AI.
        val timeQuestion = prompt.lowercase(Locale("id", "ID"))
            .replace("?", "").trim()
        if (timeQuestion.contains("jam berapa") ||
            timeQuestion == "sekarang jam berapa" ||
            timeQuestion.contains("pukul berapa") ||
            timeQuestion.contains("waktu sekarang")) {
            val now = java.util.Date(System.currentTimeMillis())
            val timeFormat = java.text.SimpleDateFormat("HH:mm", Locale("id", "ID"))
            val dateFormat = java.text.SimpleDateFormat("EEEE, dd MMMM yyyy", Locale("id", "ID"))
            val zoneFormat = java.text.SimpleDateFormat("z", Locale("id", "ID"))
            val answer = "Sekarang pukul ${timeFormat.format(now)} ${zoneFormat.format(now)}. Hari ini ${dateFormat.format(now)}."
            addBubble("JOKO-CHAN: $answer")
            if (voiceOn) {
                setCharacterState(CharacterState.SPEAKING)
                speakJoko(answer)
            }
            return
        }
        val key = try { SecureApiKey.read(this) } catch (_: Exception) { "" }
        if (key.isBlank()) {
            addBubble("JOKO-CHAN: Gemini API key belum diisi. Buka Pengaturan untuk mengaturnya.")
            return
        }
        requestInProgress = true
        runOnUiThread { sendButton.isEnabled = false; speechButton.isEnabled = false }
        setCharacterState(CharacterState.THINKING)
        addBubble("JOKO-CHAN: Menghubungkan ke Gemini...")
        thread(name = "joko-gemini-request") {
            var connection: HttpURLConnection? = null
            try {
                connection = (URL("https://generativelanguage.googleapis.com/v1beta/models/gemini-3.5-flash-lite:streamGenerateContent?alt=sse").openConnection() as HttpURLConnection).apply {
                    requestMethod = "POST"
                    connectTimeout = 15000
                    readTimeout = 60000
                    setRequestProperty("x-goog-api-key", key)
                    setRequestProperty("Content-Type", "application/json; charset=utf-8")
                    setRequestProperty("Accept", "text/event-stream")
                    doOutput = true
                }
                val contents = JSONArray().put(
                    JSONObject().put("role", "user").put(
                        "parts", JSONArray().put(
                            JSONObject().put("text",
                                "Kamu adalah JOKO, asisten pribadi ramah yang berbicara bahasa Indonesia. Jawab langsung, ringkas, jelas, dan membantu.\n\nPesan pengguna: $prompt"
                            )
                        )
                    )
                )
                val body = JSONObject().put("contents", contents)
                    .put("generationConfig", JSONObject().put("thinkingConfig", JSONObject().put("thinkingLevel", "MINIMAL")).put("maxOutputTokens", 256)).toString()
                connection.outputStream.use { it.write(body.toByteArray(Charsets.UTF_8)) }
                val code = connection.responseCode
                if (code !in 200..299) {
                    val errorText = connection.errorStream?.bufferedReader()?.use { it.readText() }.orEmpty()
                    val errorJson = JSONObject(errorText.ifBlank { "{}" })
                    val detail = errorJson.optJSONObject("error")?.optString("message")
                        ?.takeIf { it.isNotBlank() } ?: "HTTP $code"
                    addBubble("JOKO-CHAN: Permintaan Gemini gagal ($code): $detail")
                    setCharacterState(CharacterState.IDLE)
                } else {
                    val answer = StringBuilder()
                    connection.inputStream.bufferedReader().useLines { lines ->
                        lines.forEach { line ->
                            if (line.startsWith("data:")) {
                                val payload = line.removePrefix("data:").trim()
                                if (payload.isNotBlank() && payload != "[DONE]") {
                                    val chunk = JSONObject(payload)
                                    val parts = chunk.optJSONArray("candidates")?.optJSONObject(0)
                                        ?.optJSONObject("content")?.optJSONArray("parts")
                                    if (parts != null) {
                                        for (i in 0 until parts.length()) {
                                            val piece = parts.optJSONObject(i)?.optString("text").orEmpty()
                                            if (piece.isNotBlank()) {
                                                answer.append(piece)
                                                val partial = answer.toString()
                                                runOnUiThread {
                                                    if (chat.childCount > 0) {
                                                        (chat.getChildAt(chat.childCount - 1) as? TextView)?.text = "JOKO-CHAN: $partial"
                                                        chatScroll.post { chatScroll.fullScroll(View.FOCUS_DOWN) }
                                                    }
                                                }
                                            }
                                        }
                                    }
                                }
                            }
                        }
                    }
                    val finalAnswer = answer.toString().trim()
                    if (finalAnswer.isBlank()) {
                        addBubble("JOKO-CHAN: Jawaban kosong. Coba kirim pesan sekali lagi.")
                        setCharacterState(CharacterState.IDLE)
                    } else if (voiceOn) {
                        runOnUiThread {
                            val useNeural = prefs.getBoolean("neural_tts_enabled", false)
                            val neuralUrl = prefs.getString("neural_tts_url", "").orEmpty()
                            val neuralToken = try { SecureTtsToken.read(this@MainActivity) } catch (_: Exception) { "" }
                            if (useNeural) {
                                neuralTts.speak(
                                    neuralUrl, neuralToken, finalAnswer,
                                    onStarted = { setCharacterState(CharacterState.SPEAKING) },
                                    onFinished = { setCharacterState(CharacterState.IDLE) },
                                    onUnavailable = { reason ->
                                        addBubble("JOKO-CHAN: Suara neural belum tersedia ($reason). Memakai suara HP.")
                                        setCharacterState(CharacterState.SPEAKING)
                                        speakJoko(finalAnswer)
                                    }
                                )
                            } else {
                                setCharacterState(CharacterState.SPEAKING)
                                speakJoko(finalAnswer)
                            }
                        }
                    } else {
                        setCharacterState(CharacterState.IDLE)
                    }
                }
            } catch (e: SocketTimeoutException) {
                setCharacterState(CharacterState.IDLE)
                addBubble("JOKO-CHAN: Server Gemini terlalu lama merespons (timeout 60 detik). Pesan sebelumnya mungkin berhasil; coba kirim ulang saat koneksi stabil.")
            } catch (e: UnknownHostException) {
                setCharacterState(CharacterState.IDLE)
                addBubble("JOKO-CHAN: Alamat server Gemini tidak dapat ditemukan. Periksa DNS atau koneksi internet HP.")
            } catch (e: Exception) {
                setCharacterState(CharacterState.IDLE)
                val detail = e.localizedMessage ?: e.javaClass.simpleName
                addBubble("JOKO-CHAN: Permintaan gagal: $detail")
            } finally {
                connection?.disconnect()
                requestInProgress = false
                runOnUiThread { sendButton.isEnabled = true; speechButton.isEnabled = true }
            }
        }
    }

    private fun startSpeech() {
        if (!voiceOn) { addBubble("Aktifkan Voice terlebih dahulu."); return }
        setCharacterState(CharacterState.LISTENING)
        try {
            val intent = Intent(RecognizerIntent.ACTION_RECOGNIZE_SPEECH).apply {
                putExtra(RecognizerIntent.EXTRA_LANGUAGE_MODEL, RecognizerIntent.LANGUAGE_MODEL_FREE_FORM)
                putExtra(RecognizerIntent.EXTRA_LANGUAGE, "id-ID")
                putExtra(RecognizerIntent.EXTRA_PROMPT, "Bicara dengan JOKO")
            }
            startActivityForResult(intent, 77)
        } catch (_: Exception) {
            setCharacterState(CharacterState.IDLE)
            addBubble("Fitur pengenalan suara tidak tersedia di perangkat ini.")
        }
    }

    @Deprecated("Deprecated in Android")
    override fun onActivityResult(requestCode: Int, resultCode: Int, data: Intent?) {
        super.onActivityResult(requestCode, resultCode, data)
        if (requestCode == 81 || requestCode == 82) {
            if (resultCode == RESULT_OK && data != null) {
                val chosen = mutableListOf<Uri>()
                val clip = data.clipData
                if (clip != null) {
                    for (i in 0 until clip.itemCount) chosen.add(clip.getItemAt(i).uri)
                } else {
                    data.data?.let { chosen.add(it) }
                }
                val target = if (requestCode == 81) positiveDatasetUris else negativeDatasetUris
                target.clear()
                target.addAll(chosen)
                datasetStatusView.text = "Dipilih " + target.size + " file WAV " +
                    (if (requestCode == 81) "positif." else "negatif.")
            }
            return
        }
        if (requestCode == 77) {
            if (resultCode == RESULT_OK) {
                val spoken = data?.getStringArrayListExtra(RecognizerIntent.EXTRA_RESULTS)?.firstOrNull()
                if (!spoken.isNullOrBlank()) { addBubble("Kamu: $spoken"); askAI(spoken) }
                else setCharacterState(CharacterState.IDLE)
            } else {
                setCharacterState(CharacterState.IDLE)
            }
        }
    }

    private fun requestNotificationPermissionIfNeeded() {
        if (Build.VERSION.SDK_INT >= 33 && checkSelfPermission(android.Manifest.permission.POST_NOTIFICATIONS) != android.content.pm.PackageManager.PERMISSION_GRANTED) {
            requestPermissions(arrayOf(android.Manifest.permission.POST_NOTIFICATIONS), 91)
        }
    }

    private fun pocoF7Guide() {
        val message = "Pengaturan yang disarankan untuk POCO F7 (HyperOS 2.0.204.0):\n\n" +
            "1. Izinkan tampil di atas aplikasi lain saat diminta oleh JOKO AI.\n" +
            "2. Buka Pengaturan > Aplikasi > Izin > Mulai otomatis di latar belakang (Background autostart), lalu aktifkan JOKO AI jika menu ini tersedia.\n" +
            "3. Buka Pengaturan > Aplikasi > Kelola aplikasi > JOKO AI > Penghemat baterai, lalu pilih Tidak ada pembatasan (No restrictions) jika tersedia.\n" +
            "4. Setelah membuka JOKO, buka layar aplikasi terbaru dan kunci kartu JOKO AI jika ikon kunci tersedia.\n" +
            "5. Jangan aktifkan Penghemat baterai ekstrem saat ingin memakai karakter mengambang.\n\n" +
            "Nama menu dapat sedikit berbeda pada versi HyperOS atau wilayah perangkat. Pengaturan ini membantu, tetapi sistem masih dapat menghentikan aplikasi saat RAM sangat terbatas."
        AlertDialog.Builder(this)
            .setTitle("Optimasi POCO F7 • HyperOS 2.0.204.0")
            .setMessage(message)
            .setPositiveButton("Buka info aplikasi") { _, _ ->
                try {
                    startActivity(Intent(Settings.ACTION_APPLICATION_DETAILS_SETTINGS, Uri.parse("package:$packageName")))
                } catch (_: Exception) { }
            }
            .setNegativeButton("Tutup", null)
            .show()
    }

    private fun setCharacterState(state: CharacterState) {
        mainCharacterRenderer?.setState(state)
        if (!prefs.getBoolean("companion_enabled", false)) return
        val intent = Intent(this, CompanionService::class.java).apply {
            action = CompanionService.ACTION_SET_STATE
            putExtra(CompanionService.EXTRA_STATE, state.name)
        }
        try { startService(intent) } catch (_: Exception) { }
    }

    private fun startCompanion() {
        if (!Settings.canDrawOverlays(this)) {
            startActivity(Intent(Settings.ACTION_MANAGE_OVERLAY_PERMISSION, Uri.parse("package:$packageName")))
            Toast.makeText(this, "Izinkan JOKO tampil di atas aplikasi lain, lalu tekan tombol lagi.", Toast.LENGTH_LONG).show()
            return
        }
        try {
            prefs.edit().putBoolean("companion_enabled", true).apply()
            val serviceIntent = Intent(this, CompanionService::class.java)
            if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O) startForegroundService(serviceIntent)
            else startService(serviceIntent)
            Toast.makeText(this, "JOKO companion dimulai. Tekan tombol ✕ pada karakter untuk menutupnya.", Toast.LENGTH_LONG).show()
        } catch (e: Exception) {
            Toast.makeText(this, "Tidak dapat menjalankan JOKO: ${e.localizedMessage}", Toast.LENGTH_LONG).show()
        }
    }

    override fun onInit(status: Int) {
        if (status == TextToSpeech.SUCCESS) {
            tts.language = Locale("id", "ID")
            applyVoice()
            tts.setOnUtteranceProgressListener(object : UtteranceProgressListener() {
                override fun onStart(utteranceId: String?) { }
                override fun onDone(utteranceId: String?) { runOnUiThread { setCharacterState(CharacterState.IDLE) } }
                @Deprecated("Deprecated in Java")
                override fun onError(utteranceId: String?) { runOnUiThread { setCharacterState(CharacterState.IDLE) } }
            })
        }
    }

    override fun onDestroy() {
        mainCharacterRenderer?.dispose()
        mainCharacterRenderer = null
        if (::tts.isInitialized) { tts.stop(); tts.shutdown() }
        if (::neuralTts.isInitialized) neuralTts.stop()
        testAudioTrack?.release(); testAudioTrack = null
        stopSupertonicPlayback()
        supertonicEngine?.release(); supertonicEngine = null
        super.onDestroy()
    }
}

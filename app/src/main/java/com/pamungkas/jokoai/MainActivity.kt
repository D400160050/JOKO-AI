package com.pamungkas.jokoai

import android.app.Activity
import android.app.AlertDialog
import android.content.Intent
import android.net.Uri
import android.os.Bundle
import android.os.Build
import android.provider.Settings
import android.speech.RecognizerIntent
import android.speech.tts.TextToSpeech
import android.speech.tts.Voice
import android.view.View
import android.widget.*
import org.json.JSONArray
import org.json.JSONObject
import java.net.HttpURLConnection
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
    private val prefs by lazy { getSharedPreferences("joko", MODE_PRIVATE) }
    private var voiceOn = true
    private var chatOn = true
    private var requestInProgress = false

    private data class TtsVoiceOption(val voice: Voice?, val label: String)

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        initializeApp()
    }

    private fun initializeApp() {
        tts = TextToSpeech(this, this)
        voiceOn = prefs.getBoolean("voice", true)
        chatOn = prefs.getBoolean("text", true)
        buildUi()
        requestNotificationPermissionIfNeeded()
        restoreHistory()
        if (chat.childCount == 0) addBubble("JOKO-CHAN: Halo! Aku JOKO. Masukkan API key OpenAI melalui Pengaturan untuk mulai ngobrol.")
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

        val controls = LinearLayout(this).apply { orientation = LinearLayout.HORIZONTAL }
        val voiceButton = Button(this).apply {
            text = if (voiceOn) "Voice: ON" else "Voice: OFF"
            setOnClickListener {
                voiceOn = !voiceOn
                prefs.edit().putBoolean("voice", voiceOn).apply()
                text = if (voiceOn) "Voice: ON" else "Voice: OFF"
                if (!voiceOn && ::tts.isInitialized) tts.stop()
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
        controls.addView(Button(this).apply { text = "Akun Google"; setOnClickListener { accountDialog() } }, LinearLayout.LayoutParams(0, -2, 1f))
        base.addView(controls)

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
        base.addView(Button(this).apply {
            text = "Pratinjau JOKO-CHAN 3D"
            setOnClickListener { startActivity(Intent(this@MainActivity, Joko3DPreviewActivity::class.java)) }
        })
        base.addView(Button(this).apply { text = "Tampilkan JOKO mengambang"; setOnClickListener { startCompanion() } })
        base.addView(Button(this).apply {
            text = "Panduan POCO F7 / HyperOS"
            setOnClickListener { pocoF7Guide() }
        })
        setContentView(base)
        updateChatVisibility()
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
        if (message.isBlank() || requestInProgress) return
        input.text.clear()
        addBubble("Kamu: $message")
        askAI(message)
    }

    private fun addBubble(message: String) {
        runOnUiThread {
            val bubble = TextView(this).apply {
                text = message
                textSize = 15f
                setTextColor(0xFFFFFFFF.toInt())
                setPadding(12, 10, 12, 10)
            }
            chat.addView(bubble)
            chatScroll.post { chatScroll.fullScroll(View.FOCUS_DOWN) }
        }
    }

    private fun restoreHistory() {
        val history = prefs.getString("history", "").orEmpty()
        if (history.isNotBlank()) {
            history.lineSequence().takeLast(60).forEach { addBubble(it) }
        }
    }

    private fun accountDialog() {
        val options = arrayOf("Login Google", "Status akun", "Aktifkan Owner", "Undang Shared User", "Terima undangan")
        AlertDialog.Builder(this)
            .setTitle("Akun JOKO AI")
            .setItems(options) { _, which ->
                when (which) {
                    0 -> startGoogleSignIn()
                    1 -> showAccountStatus()
                    2 -> activateOwnerDialog()
                    3 -> inviteSharedUser()
                    4 -> acceptInviteDialog()
                }
            }
            .setNegativeButton("Tutup", null)
            .show()
    }

    private fun activateOwnerDialog() {
        AlertDialog.Builder(this)
            .setTitle("Aktivasi Owner")
            .setMessage("Aktivasi Owner membutuhkan undangan/otorisasi dari pengelola backend. Tidak dapat ditentukan hanya dari perangkat.")
            .setPositiveButton("Mengerti", null)
            .show()
    }

    private fun inviteSharedUser() {
        val emailInput = EditText(this).apply {
            hint = "Alamat Gmail yang diundang"
            inputType = android.text.InputType.TYPE_CLASS_TEXT or android.text.InputType.TYPE_TEXT_VARIATION_EMAIL_ADDRESS
            setSingleLine(true)
        }
        AlertDialog.Builder(this)
            .setTitle("Undang Shared User")
            .setMessage("Hanya Owner aktif yang dapat membuat undangan. Tautan berlaku 24 jam dan hanya bisa diterima oleh akun Google dengan email yang cocok.")
            .setView(emailInput)
            .setPositiveButton("Buat undangan", null)
            .setNegativeButton("Batal", null)
            .create().also { dialog ->
                dialog.setOnShowListener {
                    dialog.getButton(AlertDialog.BUTTON_POSITIVE).setOnClickListener {
                        val email = emailInput.text.toString().trim()
                        if (!android.util.Patterns.EMAIL_ADDRESS.matcher(email).matches()) {
                            emailInput.error = "Masukkan alamat email yang valid"
                            return@setOnClickListener
                        }
                        dialog.getButton(AlertDialog.BUTTON_POSITIVE).isEnabled = false
                        AccountAuth.createSharedUserInvite(this, email) { result ->
                            runOnUiThread {
                                dialog.dismiss()
                                result.onSuccess { inviteUrl ->
                                    val share = Intent(Intent.ACTION_SEND).apply {
                                        type = "text/plain"
                                        putExtra(Intent.EXTRA_SUBJECT, "Undangan JOKO AI")
                                        putExtra(Intent.EXTRA_TEXT, "Undangan JOKO AI untuk $email. Buka tautan ini dan login dengan akun Google yang diundang:\n$inviteUrl")
                                    }
                                    startActivity(Intent.createChooser(share, "Kirim undangan JOKO AI"))
                                }.onFailure { error ->
                                    Toast.makeText(this, "Gagal membuat undangan: ${error.localizedMessage}", Toast.LENGTH_LONG).show()
                                }
                            }
                        }
                    }
                }
                dialog.show()
            }
    }

    private fun acceptInviteDialog() {
        val linkInput = EditText(this).apply {
            hint = "Tempel tautan undangan"
            inputType = android.text.InputType.TYPE_CLASS_TEXT or android.text.InputType.TYPE_TEXT_VARIATION_URI
            setSingleLine(false)
        }
        AlertDialog.Builder(this)
            .setTitle("Terima undangan")
            .setMessage("Login terlebih dahulu menggunakan Google yang menerima undangan, lalu tempel tautan undangannya.")
            .setView(linkInput)
            .setPositiveButton("Terima", null)
            .setNegativeButton("Batal", null)
            .create().also { dialog ->
                dialog.setOnShowListener {
                    dialog.getButton(AlertDialog.BUTTON_POSITIVE).setOnClickListener {
                        val uri = android.net.Uri.parse(linkInput.text.toString().trim())
                        val inviteId = uri.getQueryParameter("inviteId").orEmpty()
                        val token = uri.getQueryParameter("token").orEmpty()
                        if (inviteId.isBlank() || token.isBlank()) {
                            linkInput.error = "Tautan undangan tidak valid"
                            return@setOnClickListener
                        }
                        dialog.getButton(AlertDialog.BUTTON_POSITIVE).isEnabled = false
                        AccountAuth.acceptSharedUserInvite(inviteId, token) { result ->
                            runOnUiThread {
                                dialog.dismiss()
                                result.onSuccess {
                                    AccountAuth.registerCurrentDevice(this) { registration ->
                                        runOnUiThread {
                                            registration.onSuccess {
                                                Toast.makeText(this, "Undangan diterima dan perangkat ini sudah didaftarkan.", Toast.LENGTH_LONG).show()
                                                showAccountStatus()
                                            }.onFailure { error ->
                                                Toast.makeText(this, "Undangan diterima, tetapi registrasi perangkat gagal: ${error.localizedMessage}", Toast.LENGTH_LONG).show()
                                            }
                                        }
                                    }
                                }.onFailure { error ->
                                    Toast.makeText(this, "Undangan gagal diterima: ${error.localizedMessage}", Toast.LENGTH_LONG).show()
                                }
                            }
                        }
                    }
                }
                dialog.show()
            }
    }

    private fun showAccountStatus() {
        AccountAuth.accessStatus { result ->
            runOnUiThread {
                result.onSuccess { (role, status) ->
                    AlertDialog.Builder(this)
                        .setTitle("Status akses JOKO AI")
                        .setMessage("Akun: ${AccountAuth.currentEmail()}\nPeran: $role\nStatus: $status\n\nPeran hanya dibaca dari token Firebase yang diterbitkan server, bukan dari data lokal.")
                        .setPositiveButton("OK", null)
                        .show()
                }.onFailure { error ->
                    Toast.makeText(this, "Gagal memeriksa akses: ${error.localizedMessage}", Toast.LENGTH_LONG).show()
                }
            }
        }
    }

    private fun startGoogleSignIn() {
        if (!AccountAuth.isConfigured(this)) {
            AlertDialog.Builder(this)
                .setTitle("Google Sign-In belum dikonfigurasi")
                .setMessage("Firebase project, google-services.json, dan Google provider belum disiapkan. Belum ada akun yang ditetapkan sebagai Owner.")
                .setPositiveButton("Mengerti", null)
                .show()
            return
        }
        try {
            startActivityForResult(AccountAuth.createSignInIntent(this), AccountAuth.REQUEST_GOOGLE_SIGN_IN)
        } catch (e: Exception) {
            Toast.makeText(this, "Tidak dapat membuka Google Sign-In: ${e.localizedMessage}", Toast.LENGTH_LONG).show()
        }
    }

    private fun settingsDialog() {
        val box = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            setPadding(20, 8, 20, 0)
        }
        val key = EditText(this).apply {
            hint = "OpenAI API key"
            inputType = android.text.InputType.TYPE_CLASS_TEXT or android.text.InputType.TYPE_TEXT_VARIATION_PASSWORD
            setText(SecureApiKey.read(this@MainActivity))
        }
        box.addView(key)

        box.addView(TextView(this).apply {
            text = "Pilih suara yang benar-benar tersedia pada mesin TTS perangkat:"
            textSize = 13f
            setPadding(0, 12, 0, 6)
        })

        val allVoices = if (::tts.isInitialized) tts.voices?.toList().orEmpty() else emptyList()
        val indonesianVoices = allVoices.filter { it.locale.language == "id" }
        val voicesToShow = (indonesianVoices.ifEmpty { allVoices }).sortedWith(
            compareBy<Voice>(
                { if (isLikelyFemaleVoice(it)) 0 else 1 },
                { it.locale.toLanguageTag() },
                { it.name }
            )
        )
        val options = mutableListOf(TtsVoiceOption(null, "Otomatis • Bahasa Indonesia"))
        voicesToShow.forEach { voice ->
            options.add(TtsVoiceOption(voice, describeVoice(voice)))
        }

        val voiceSpinner = Spinner(this).apply {
            adapter = ArrayAdapter(
                this@MainActivity,
                android.R.layout.simple_spinner_dropdown_item,
                options.map { it.label }
            )
            val savedName = prefs.getString("tts_voice_name", null)
            val savedIndex = options.indexOfFirst { it.voice?.name == savedName }
            setSelection(if (savedIndex >= 0) savedIndex else 0)
        }
        box.addView(voiceSpinner)

        val voiceInfo = TextView(this).apply {
            text = if (voicesToShow.isEmpty()) {
                "Belum ada daftar voice yang dilaporkan mesin TTS. Periksa mesin Text-to-Speech di pengaturan Android."
            } else {
                "Daftar di atas adalah voice bawaan/terpasang di HP. Paket suara anime F1–F5 belum ada di APK ini, jadi tidak akan ditampilkan sebagai pilihan palsu."
            }
            textSize = 12f
            setPadding(0, 6, 0, 6)
        }
        box.addView(voiceInfo)

        box.addView(Button(this).apply {
            text = "Coba suara yang dipilih"
            setOnClickListener {
                if (!::tts.isInitialized) {
                    Toast.makeText(this@MainActivity, "Mesin suara belum siap.", Toast.LENGTH_SHORT).show()
                    return@setOnClickListener
                }
                try {
                    tts.stop()
                    val option = options.getOrNull(voiceSpinner.selectedItemPosition)
                    if (option?.voice != null) tts.voice = option.voice
                    else tts.language = Locale("id", "ID")
                    tts.speak(
                        "Halo! Aku JOKO-CHAN. Senang bisa berbicara denganmu.",
                        TextToSpeech.QUEUE_FLUSH,
                        null,
                        "joko-voice-preview"
                    )
                } catch (error: Exception) {
                    Toast.makeText(this@MainActivity, "Voice tidak bisa diputar: ${error.localizedMessage}", Toast.LENGTH_LONG).show()
                }
            }
        })

        AlertDialog.Builder(this).setTitle("Pengaturan JOKO").setView(box)
            .setPositiveButton("Simpan") { _, _ ->
                try {
                    SecureApiKey.write(this, key.text.toString().trim())
                } catch (e: Exception) {
                    Toast.makeText(this, "Gagal menyimpan API key secara aman: ${e.localizedMessage}", Toast.LENGTH_LONG).show()
                    return@setPositiveButton
                }
                val selectedVoice = options.getOrNull(voiceSpinner.selectedItemPosition)?.voice
                prefs.edit().apply {
                    if (selectedVoice == null) remove("tts_voice_name")
                    else putString("tts_voice_name", selectedVoice.name)
                    apply()
                }
                applyVoice()
                Toast.makeText(this, "Pengaturan dan pilihan suara disimpan.", Toast.LENGTH_SHORT).show()
            }.setNegativeButton("Batal", null).show()
    }

    private fun isLikelyFemaleVoice(voice: Voice): Boolean {
        val name = voice.name.lowercase(Locale.ROOT)
        return name.contains("female") || name.contains("woman") || name.contains("feminine")
    }

    private fun describeVoice(voice: Voice): String {
        val genderLabel = when {
            isLikelyFemaleVoice(voice) -> "perempuan"
            voice.name.lowercase(Locale.ROOT).let {
                it.contains("male") || it.contains("man") || it.contains("masculine")
            } -> "laki-laki"
            else -> "gender tidak ditandai"
        }
        return "${voice.locale.toLanguageTag()} • $genderLabel • ${voice.name}"
    }

    private fun applyVoice() {
        if (!::tts.isInitialized) return
        val available = tts.voices.orEmpty()
        val savedName = prefs.getString("tts_voice_name", null)
        val savedVoice = available.firstOrNull { it.name == savedName }
        if (savedVoice != null) {
            tts.voice = savedVoice
            return
        }

        // Legacy preference: prefer a clearly labelled Indonesian female voice,
        // but never silently substitute an arbitrary (possibly male) voice.
        val femaleIndonesian = available.firstOrNull {
            it.locale.language == "id" && isLikelyFemaleVoice(it)
        }
        if (femaleIndonesian != null) {
            tts.voice = femaleIndonesian
        } else {
            tts.language = Locale("id", "ID")
        }
    }

    private fun askAI(prompt: String) {
        val key = try { SecureApiKey.read(this) } catch (_: Exception) { "" }
        if (key.isBlank()) {
            addBubble("JOKO-CHAN: API key belum diisi. Buka Pengaturan untuk mengaturnya.")
            return
        }
        requestInProgress = true
        runOnUiThread { sendButton.isEnabled = false; speechButton.isEnabled = false }
        addBubble("JOKO-CHAN: Sebentar ya, aku sedang berpikir...")
        thread(name = "joko-openai-request") {
            var connection: HttpURLConnection? = null
            try {
                connection = (URL("https://api.openai.com/v1/chat/completions").openConnection() as HttpURLConnection).apply {
                    requestMethod = "POST"
                    connectTimeout = 20000
                    readTimeout = 45000
                    setRequestProperty("Authorization", "Bearer $key")
                    setRequestProperty("Content-Type", "application/json; charset=utf-8")
                    doOutput = true
                }
                val messages = JSONArray()
                    .put(JSONObject().put("role", "system").put("content", "Kamu adalah JOKO, asisten pribadi ramah yang berbicara bahasa Indonesia. Jawab ringkas, jelas, dan membantu."))
                    .put(JSONObject().put("role", "user").put("content", prompt))
                val body = JSONObject().put("model", "gpt-4o-mini").put("messages", messages)
                    .put("temperature", 0.7).toString()
                connection.outputStream.use { it.write(body.toByteArray(Charsets.UTF_8)) }
                val code = connection.responseCode
                val stream = if (code in 200..299) connection.inputStream else connection.errorStream
                val response = stream?.bufferedReader()?.use { it.readText() }.orEmpty()
                val json = JSONObject(response.ifBlank { "{}" })
                val answer = if (code in 200..299) {
                    json.optJSONArray("choices")?.optJSONObject(0)?.optJSONObject("message")?.optString("content")
                        ?.takeIf { it.isNotBlank() } ?: "Maaf, jawaban AI kosong. Coba lagi."
                } else {
                    val detail = json.optJSONObject("error")?.optString("message")
                        ?.takeIf { it.isNotBlank() } ?: "HTTP $code"
                    "Permintaan AI gagal ($code): $detail"
                }
                addBubble("JOKO-CHAN: $answer")
                if (voiceOn && answer.isNotBlank()) runOnUiThread {
                    tts.speak(answer, TextToSpeech.QUEUE_FLUSH, null, "joko-answer")
                }
            } catch (e: Exception) {
                addBubble("JOKO-CHAN: Tidak dapat terhubung. Periksa internet dan konfigurasi API. (${e.localizedMessage ?: "kesalahan tidak diketahui"})")
            } finally {
                connection?.disconnect()
                requestInProgress = false
                runOnUiThread { sendButton.isEnabled = true; speechButton.isEnabled = true }
            }
        }
    }

    private fun startSpeech() {
        if (!voiceOn) { addBubble("Aktifkan Voice terlebih dahulu."); return }
        try {
            val intent = Intent(RecognizerIntent.ACTION_RECOGNIZE_SPEECH).apply {
                putExtra(RecognizerIntent.EXTRA_LANGUAGE_MODEL, RecognizerIntent.LANGUAGE_MODEL_FREE_FORM)
                putExtra(RecognizerIntent.EXTRA_LANGUAGE, "id-ID")
                putExtra(RecognizerIntent.EXTRA_PROMPT, "Bicara dengan JOKO")
            }
            startActivityForResult(intent, 77)
        } catch (_: Exception) {
            addBubble("Fitur pengenalan suara tidak tersedia di perangkat ini.")
        }
    }

    @Deprecated("Deprecated in Android")
    override fun onActivityResult(requestCode: Int, resultCode: Int, data: Intent?) {
        super.onActivityResult(requestCode, resultCode, data)
        if (requestCode == AccountAuth.REQUEST_GOOGLE_SIGN_IN) {
            if (resultCode == RESULT_OK) {
                AccountAuth.completeSignIn(this, data) { result ->
                    runOnUiThread {
                        result.onSuccess { email ->
                            Toast.makeText(this, "Login Google berhasil: $email", Toast.LENGTH_LONG).show()
                            showAccountStatus()
                        }.onFailure { error ->
                            Toast.makeText(this, "Login Google gagal: ${error.localizedMessage}", Toast.LENGTH_LONG).show()
                        }
                    }
                }
            }
            return
        }
        if (requestCode == 77 && resultCode == RESULT_OK) {
            val spoken = data?.getStringArrayListExtra(RecognizerIntent.EXTRA_RESULTS)?.firstOrNull()
            if (!spoken.isNullOrBlank()) { addBubble("Kamu: $spoken"); askAI(spoken) }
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

    private fun startCompanion() {
        if (!Settings.canDrawOverlays(this)) {
            startActivity(Intent(Settings.ACTION_MANAGE_OVERLAY_PERMISSION, Uri.parse("package:$packageName")))
            Toast.makeText(this, "Izinkan JOKO tampil di atas aplikasi lain, lalu tekan tombol lagi.", Toast.LENGTH_LONG).show()
            return
        }
        try {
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
        }
    }

    override fun onDestroy() {
        if (::tts.isInitialized) { tts.stop(); tts.shutdown() }
        super.onDestroy()
    }
}

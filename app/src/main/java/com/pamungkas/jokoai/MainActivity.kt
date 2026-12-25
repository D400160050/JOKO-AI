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
import android.util.Log
import android.view.View
import android.widget.*
import org.json.JSONArray
import org.json.JSONObject
import java.io.File
import java.io.FileOutputStream
import java.io.IOException
import java.net.HttpURLConnection
import java.net.URL
import java.security.MessageDigest
import java.util.Locale
import java.util.concurrent.Executors
import com.google.ai.edge.litertlm.Backend
import com.google.ai.edge.litertlm.Contents
import com.google.ai.edge.litertlm.Conversation
import com.google.ai.edge.litertlm.ConversationConfig
import com.google.ai.edge.litertlm.Engine
import com.google.ai.edge.litertlm.EngineConfig
import com.google.ai.edge.litertlm.Message
import com.google.ai.edge.litertlm.SamplerConfig
import com.google.ai.edge.litertlm.ThinkingConfig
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

    companion object {
        private const val LOCAL_MODEL_FILE = "gemma-4-E2B-it.litertlm"
        // Pin the model revision so the checksum remains stable and downloads are reproducible.
        private const val LOCAL_MODEL_URL =
            "https://huggingface.co/litert-community/gemma-4-E2B-it-litert-lm/resolve/9472425c4886465203b5785cc4cf8a70e9b4f991/gemma-4-E2B-it.litertlm"
        private const val LOCAL_MODEL_SHA256 =
            "ab7838cdfc8f77e54d8ca45eadceb20452d9f01e4bfade03e5dce27911b27e42"
        private const val MIN_LOCAL_MODEL_BYTES = 2300L * 1024L * 1024L
        private const val MAX_LOCAL_MODEL_BYTES = 2800L * 1024L * 1024L
        private const val MAX_CONTEXT_TOKENS = 2048
        private const val MAX_OUTPUT_TOKENS = 512
        private const val TAG = "JokoLocalAI"
    }

    private lateinit var aiStatusLabel: TextView
    private lateinit var prepareAiButton: Button
    private val localAiExecutor = Executors.newSingleThreadExecutor()
    // Native Engine and Conversation are only touched by localAiExecutor.
    private var localAiEngine: Engine? = null
    private var localAiConversation: Conversation? = null
    private var modelPreparationInProgress = false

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
        if (chat.childCount == 0) addBubble("JOKO-CHAN: Halo! Aku JOKO. Gemma 4 lokal bisa disiapkan lewat tombol di bawah; model hanya diunduh satu kali.")
        setLocalAiStatus(if (isLocalModelFileValid(File(filesDir, LOCAL_MODEL_FILE))) "Model AI lokal tersedia • offline" else "AI lokal belum disiapkan • tidak perlu API key")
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
                if (!voiceOn) tts.stop()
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

        aiStatusLabel = TextView(this).apply {
            text = "AI lokal belum disiapkan • tidak perlu API key"
            textSize = 12f
            setTextColor(0xFFBDA8FF.toInt())
            setPadding(4, 8, 4, 2)
        }
        base.addView(aiStatusLabel, LinearLayout.LayoutParams(-1, -2))

        prepareAiButton = Button(this).apply {
            text = "Siapkan Gemma 4 • unduh ±2,58 GB"
            setOnClickListener { prepareLocalAI() }
        }
        base.addView(prepareAiButton, LinearLayout.LayoutParams(-1, -2))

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
        if (message.isEmpty() || requestInProgress || modelPreparationInProgress) return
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

    private fun accountDialog() {
        val email = AccountAuth.currentEmail()
        if (email == null) {
            startGoogleSignIn()
            return
        }
        AlertDialog.Builder(this)
            .setTitle("Akun JOKO AI")
            .setMessage("Login sebagai: $email")
            .setItems(arrayOf("Periksa hak akses", "Aktifkan Owner", "Undang Shared User", "Terima undangan", "Daftarkan perangkat ini", "Verifikasi perangkat ini", "Kelola perangkat", "Keluar")) { _, which ->
                when (which) {
                    0 -> showAccountStatus()
                    1 -> bootstrapOwner()
                    2 -> inviteSharedUser()
                    3 -> acceptInviteDialog()
                    4 -> registerThisDevice()
                    5 -> verifyThisDevice()
                    6 -> manageDevices()
                    7 -> AccountAuth.signOut(this) {
                        Toast.makeText(this, "Akun Google sudah keluar dari JOKO AI.", Toast.LENGTH_SHORT).show()
                    }
                }
            }
            .setNegativeButton("Tutup", null)
            .show()
    }

    private fun registerThisDevice() {
        AccountAuth.registerCurrentDevice(this) { result ->
            runOnUiThread {
                result.onSuccess {
                    Toast.makeText(this, "Perangkat ini berhasil didaftarkan.", Toast.LENGTH_LONG).show()
                }.onFailure { error ->
                    Toast.makeText(this, "Gagal mendaftarkan perangkat: ${error.localizedMessage}", Toast.LENGTH_LONG).show()
                }
            }
        }
    }

    private fun verifyThisDevice() {
        AccountAuth.verifyCurrentDevice(this) { result ->
            runOnUiThread {
                result.onSuccess {
                    Toast.makeText(this, "Perangkat ini aktif dan terdaftar.", Toast.LENGTH_LONG).show()
                }.onFailure { error ->
                    Toast.makeText(this, "Verifikasi perangkat gagal: ${error.localizedMessage}. Jika belum terdaftar, daftarkan perangkat ini terlebih dahulu.", Toast.LENGTH_LONG).show()
                }
            }
        }
    }

    private fun manageDevices() {
        AccountAuth.accessStatus { statusResult ->
            statusResult.onFailure { error ->
                runOnUiThread { Toast.makeText(this, "Tidak dapat memeriksa hak akses: ${error.localizedMessage}", Toast.LENGTH_LONG).show() }
            }
            statusResult.onSuccess { (role, status) ->
                if (status != "active") {
                    runOnUiThread { Toast.makeText(this, "Akun belum aktif.", Toast.LENGTH_LONG).show() }
                } else if (role == "owner") {
                    AccountAuth.listManagedAccounts(this) { accountsResult ->
                        runOnUiThread {
                            accountsResult.onSuccess { accounts ->
                                val options = accounts.map { "${it["email"]} • ${it["role"]} • ${it["status"]}" }.toTypedArray()
                                if (options.isEmpty()) {
                                    Toast.makeText(this, "Belum ada akun terdaftar.", Toast.LENGTH_SHORT).show()
                                } else {
                                    AlertDialog.Builder(this).setTitle("Pilih akun untuk melihat perangkat")
                                        .setItems(options) { _, which ->
                                            val uid = accounts[which]["uid"] as? String ?: return@setItems
                                            showDevicesFor(uid, options[which])
                                        }.setNegativeButton("Tutup", null).show()
                                }
                            }.onFailure { error ->
                                Toast.makeText(this, "Gagal memuat akun: ${error.localizedMessage}", Toast.LENGTH_LONG).show()
                            }
                        }
                    }
                } else {
                    showDevicesFor(null, "Perangkat saya")
                }
            }
        }
    }

    private fun showDevicesFor(uid: String?, title: String) {
        AccountAuth.listManagedDevices(this, uid) { result ->
            runOnUiThread {
                result.onSuccess { data ->
                    val devices = data["devices"] as? List<*> ?: emptyList<Any>()
                    val rows = devices.filterIsInstance<Map<*, *>>()
                    if (rows.isEmpty()) {
                        AlertDialog.Builder(this).setTitle("Perangkat").setMessage("Belum ada perangkat terdaftar.")
                            .setPositiveButton("OK", null).show()
                        return@onSuccess
                    }
                    val labels = rows.map { row ->
                        "${row["label"] ?: "Android"} • ${row["status"] ?: "unknown"}\nID: ${row["deviceId"]}"
                    }.toTypedArray()
                    AlertDialog.Builder(this).setTitle(title)
                        .setItems(labels) { _, which ->
                            val row = rows[which]
                            val deviceId = row["deviceId"] as? String ?: return@setItems
                            val ownerUid = uid ?: (data["uid"] as? String) ?: return@setItems
                            if (row["status"] == "revoked") {
                                Toast.makeText(this, "Perangkat ini sudah dicabut.", Toast.LENGTH_SHORT).show()
                            } else {
                                AlertDialog.Builder(this).setTitle("Cabut akses perangkat?")
                                    .setMessage("Akses perangkat ini akan ditandai dicabut. Perangkat lain tidak diubah.")
                                    .setPositiveButton("Cabut") { _, _ ->
                                        AccountAuth.revokeDevice(this, ownerUid, deviceId) { revokeResult ->
                                            runOnUiThread {
                                                revokeResult.onSuccess {
                                                    Toast.makeText(this, "Akses perangkat dicabut.", Toast.LENGTH_LONG).show()
                                                    showDevicesFor(uid, title)
                                                }.onFailure { error ->
                                                    Toast.makeText(this, "Gagal mencabut akses: ${error.localizedMessage}", Toast.LENGTH_LONG).show()
                                                }
                                            }
                                        }
                                    }
                                    .setNegativeButton("Batal", null).show()
                            }
                        }.setNegativeButton("Tutup", null).show()
                }.onFailure { error ->
                    Toast.makeText(this, "Gagal memuat perangkat: ${error.localizedMessage}", Toast.LENGTH_LONG).show()
                }
            }
        }
    }

    private fun bootstrapOwner() {
        AlertDialog.Builder(this)
            .setTitle("Aktifkan Owner")
            .setMessage("Server hanya akan menerima akun Google terverifikasi yang emailnya sudah dikonfigurasi sebagai Owner. Akun lain akan ditolak.")
            .setPositiveButton("Lanjutkan") { _, _ ->
                AccountAuth.bootstrapOwner { result ->
                    runOnUiThread {
                        result.onSuccess {
                            AccountAuth.registerCurrentDevice(this) { registration ->
                                runOnUiThread {
                                    registration.onSuccess {
                                        Toast.makeText(this, "Owner aktif dan perangkat ini sudah didaftarkan.", Toast.LENGTH_LONG).show()
                                        showAccountStatus()
                                    }.onFailure { error ->
                                        Toast.makeText(this, "Owner aktif, tetapi registrasi perangkat gagal: ${error.localizedMessage}", Toast.LENGTH_LONG).show()
                                    }
                                }
                            }
                        }.onFailure { error ->
                            Toast.makeText(this, "Aktivasi Owner ditolak/gagal: ${error.localizedMessage}", Toast.LENGTH_LONG).show()
                        }
                    }
                }
            }
            .setNegativeButton("Batal", null)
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

        box.addView(TextView(this).apply {
            text = "Chat AI online belum dihubungkan. Pengaturan suara JOKO tetap bisa digunakan."
            textSize = 13f
            setPadding(0, 4, 0, 12)
        })

        box.addView(TextView(this).apply {
            text = "Pilih suara yang tersedia pada mesin TTS perangkat:"
            textSize = 13f
            setPadding(0, 4, 0, 6)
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
        voicesToShow.forEach { voice -> options.add(TtsVoiceOption(voice, describeVoice(voice))) }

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

        box.addView(TextView(this).apply {
            text = if (voicesToShow.isEmpty()) {
                "Mesin TTS belum melaporkan voice yang tersedia. Periksa pengaturan Text-to-Speech Android."
            } else {
                "Pilihan suara berasal dari voice yang sudah terpasang di HP. Paket suara anime F1–F5 belum dimasukkan ke APK ini."
            }
            textSize = 12f
            setPadding(0, 6, 0, 6)
        })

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
            .setPositiveButton("Simpan suara") { _, _ ->
                val selectedVoice = options.getOrNull(voiceSpinner.selectedItemPosition)?.voice
                prefs.edit().apply {
                    if (selectedVoice == null) remove("tts_voice_name")
                    else putString("tts_voice_name", selectedVoice.name)
                    apply()
                }
                applyVoice()
                Toast.makeText(this, "Pilihan suara disimpan.", Toast.LENGTH_SHORT).show()
            }.setNegativeButton("Tutup", null).show()
    }

    private fun isLikelyFemaleVoice(voice: Voice): Boolean {
        val name = voice.name.lowercase(Locale.ROOT)
        return name.contains("female") || name.contains("woman") || name.contains("feminine")
    }

    private fun describeVoice(voice: Voice): String {
        val name = voice.name.lowercase(Locale.ROOT)
        val genderLabel = when {
            isLikelyFemaleVoice(voice) -> "perempuan"
            name.contains("male") || name.contains("man") || name.contains("masculine") -> "laki-laki"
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

        // Only auto-select a clearly labelled Indonesian female voice.
        // Never silently replace the requested female profile with an arbitrary voice.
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
        val modelFile = File(filesDir, LOCAL_MODEL_FILE)
        if (isLocalModelFileValid(modelFile)) {
            startLocalAI(prompt)
            return
        }

        AlertDialog.Builder(this)
            .setTitle("Siapkan AI Lokal Gratis")
            .setMessage(
                "JOKO akan mengunduh model Gemma 4 E2B sekitar 2,58 GB satu kali. " +
                    "Sesudah itu, chat diproses langsung di HP dan bisa dipakai offline. " +
                    "Gunakan Wi-Fi dan pastikan ruang penyimpanan mencukupi."
            )
            .setPositiveButton("Unduh & lanjutkan") { _, _ -> startLocalAI(prompt) }
            .setNegativeButton("Nanti", null)
            .show()
    }

    private fun prepareLocalAI() {
        if (requestInProgress || modelPreparationInProgress) return
        val modelFile = File(filesDir, LOCAL_MODEL_FILE)
        if (isLocalModelFileValid(modelFile)) {
            startLocalAI(null)
            return
        }
        AlertDialog.Builder(this)
            .setTitle("Unduh AI Lokal")
            .setMessage(
                "Model Gemma 4 E2B berukuran sekitar 2,58 GB. Model disimpan di perangkat " +
                    "dan hanya perlu diunduh sekali. Setelah siap, JOKO dapat menjawab tanpa API key " +
                    "dan tanpa koneksi internet."
            )
            .setPositiveButton("Unduh model") { _, _ -> startLocalAI(null) }
            .setNegativeButton("Batal", null)
            .show()
    }

    private fun startLocalAI(prompt: String?) {
        if (requestInProgress || modelPreparationInProgress) return
        modelPreparationInProgress = true
        requestInProgress = prompt != null
        setLocalAiUiBusy(true)
        setLocalAiStatus(if (prompt == null) "Menyiapkan AI lokal..." else "JOKO sedang menyiapkan AI lokal...")

        localAiExecutor.execute {
            try {
                val modelFile = ensureLocalModel()
                initializeLocalAi(modelFile, prompt)

                val answer = if (prompt == null) {
                    null
                } else {
                    setLocalAiStatus("Gemma 4 sedang memproses pesan di perangkat...")
                    localAiConversation?.sendMessage(
                        prompt,
                        thinkingConfig = ThinkingConfig(enableThinking = false),
                        maxOutputToken = MAX_OUTPUT_TOKENS
                    )?.toString()?.trim().orEmpty()
                        .ifBlank { "Maaf, model lokal belum menghasilkan jawaban. Coba dengan pertanyaan yang lebih singkat." }
                }

                runOnUiThread {
                    modelPreparationInProgress = false
                    requestInProgress = false
                    setLocalAiUiBusy(false)
                    setLocalAiStatus("AI lokal siap • berjalan offline")
                    if (!answer.isNullOrBlank()) {
                        addBubble("JOKO-CHAN: $answer")
                        if (voiceOn && !isFinishing && ::tts.isInitialized) {
                            try {
                                tts.speak(answer, TextToSpeech.QUEUE_FLUSH, null, "joko-answer")
                            } catch (error: Exception) {
                                Log.w(TAG, "TTS playback failed", error)
                            }
                        }
                    }
                }
            } catch (error: Throwable) {
                Log.e(TAG, "Local AI preparation or inference failed", error)
                runOnUiThread {
                    modelPreparationInProgress = false
                    requestInProgress = false
                    setLocalAiUiBusy(false)
                    setLocalAiStatus("AI lokal belum siap • periksa ruang penyimpanan atau coba lagi")
                    val detail = error.localizedMessage ?: error.javaClass.simpleName
                    addBubble("JOKO-CHAN: AI lokal gagal disiapkan: $detail")
                }
            }
        }
    }

    private fun setLocalAiUiBusy(busy: Boolean) {
        if (::prepareAiButton.isInitialized) {
            prepareAiButton.isEnabled = !busy
            prepareAiButton.text = if (busy) "Menyiapkan AI lokal..." else "Siapkan Gemma 4 • unduh ±2,58 GB"
        }
        if (::sendButton.isInitialized) sendButton.isEnabled = !busy
        if (::speechButton.isInitialized) speechButton.isEnabled = !busy
    }

    private fun setLocalAiStatus(message: String) {
        runOnUiThread {
            if (::aiStatusLabel.isInitialized && !isFinishing) {
                aiStatusLabel.text = message
            }
        }
    }

    private fun isLocalModelFileValid(file: File): Boolean {
        return file.isFile &&
            file.length() in MIN_LOCAL_MODEL_BYTES..MAX_LOCAL_MODEL_BYTES
    }

    private fun ensureLocalModel(): File {
        val target = File(filesDir, LOCAL_MODEL_FILE)
        if (isLocalModelFileValid(target)) return target

        if (target.exists() && !target.delete()) {
            throw IOException("File model lama tidak dapat dihapus.")
        }

        val temporary = File(filesDir, "$LOCAL_MODEL_FILE.download")
        if (temporary.exists()) temporary.delete()

        val connection = (URL(LOCAL_MODEL_URL).openConnection() as HttpURLConnection).apply {
            instanceFollowRedirects = true
            connectTimeout = 30000
            readTimeout = 120000
            requestMethod = "GET"
            setRequestProperty("User-Agent", "JOKO-AI-Android")
        }

        try {
            val responseCode = connection.responseCode
            if (responseCode !in 200..299) {
                throw IOException("Server model mengembalikan HTTP $responseCode.")
            }

            val expectedBytes = connection.contentLengthLong
            if (expectedBytes > MAX_LOCAL_MODEL_BYTES) {
                throw IOException("Ukuran model melebihi batas yang diharapkan.")
            }

            var downloaded = 0L
            var lastPercent = -1
            val sha256 = MessageDigest.getInstance("SHA-256")
            connection.inputStream.use { inputStream ->
                FileOutputStream(temporary).use { outputStream ->
                    val buffer = ByteArray(128 * 1024)
                    while (true) {
                        val count = inputStream.read(buffer)
                        if (count < 0) break
                        if (count == 0) continue
                        downloaded += count
                        if (downloaded > MAX_LOCAL_MODEL_BYTES) {
                            throw IOException("Ukuran unduhan model tidak wajar.")
                        }
                        outputStream.write(buffer, 0, count)
                        sha256.update(buffer, 0, count)

                        val status = if (expectedBytes > 0) {
                            val percent = ((downloaded * 100L) / expectedBytes).toInt().coerceIn(0, 100)
                            if (percent != lastPercent) {
                                lastPercent = percent
                                "Mengunduh Gemma 4: $percent%"
                            } else null
                        } else {
                            if (downloaded / (10L * 1024L * 1024L) !=
                                (downloaded - count) / (10L * 1024L * 1024L)
                            ) "Mengunduh Gemma 4: ${downloaded / (1024L * 1024L)} MiB" else null
                        }
                        if (status != null) setLocalAiStatus(status)
                    }
                    outputStream.fd.sync()
                }
            }

            if (expectedBytes > 0 && downloaded != expectedBytes) {
                throw IOException("Unduhan belum lengkap ($downloaded dari $expectedBytes byte).")
            }
            if (downloaded !in MIN_LOCAL_MODEL_BYTES..MAX_LOCAL_MODEL_BYTES) {
                throw IOException("Ukuran file Gemma 4 tidak sesuai. Unduh ulang dengan koneksi stabil.")
            }
            val actualSha256 = sha256.digest().joinToString("") { byte ->
                "%02x".format(byte.toInt() and 0xff)
            }
            if (!actualSha256.equals(LOCAL_MODEL_SHA256, ignoreCase = true)) {
                throw IOException("Checksum Gemma 4 tidak cocok. File unduhan ditolak demi keamanan.")
            }
            if (!temporary.renameTo(target)) {
                throw IOException("Model sudah diunduh tetapi tidak dapat dipindahkan ke penyimpanan aplikasi.")
            }
            return target
        } catch (error: Exception) {
            temporary.delete()
            throw error
        } finally {
            connection.disconnect()
        }
    }

    private fun initializeLocalAi(modelFile: File, currentPrompt: String?) {
        if (localAiConversation != null) return

        setLocalAiStatus("Memuat model Gemma 4 di perangkat...")
        val candidateEngine = Engine(
            EngineConfig(
                modelPath = modelFile.absolutePath,
                backend = Backend.CPU(threadCount = 4),
                maxNumTokens = MAX_CONTEXT_TOKENS,
                cacheDir = cacheDir.absolutePath
            )
        )
        // Initialization blocks, so this method is called only by localAiExecutor.
        // Never store or close an Engine whose initialize() call failed.
        candidateEngine.initialize()

        try {
            val conversation = candidateEngine.createConversation(
                ConversationConfig(
                    systemInstruction = Contents.of(
                        "Kamu adalah JOKO-CHAN, asisten pribadi yang ramah, ceria, dan membantu. " +
                            "Gunakan bahasa Indonesia secara natural kecuali pengguna meminta bahasa lain. " +
                            "Jawab dengan jelas dan tidak mengarang fakta. Jika tidak tahu, katakan tidak tahu. " +
                            "Jangan memberikan panduan untuk tindakan berbahaya atau melanggar hukum."
                    ),
                    initialMessages = loadLocalConversationHistory(currentPrompt),
                    samplerConfig = SamplerConfig(topK = 40, topP = 0.9, temperature = 0.7),
                    thinkingConfig = ThinkingConfig(enableThinking = false),
                    maxOutputToken = MAX_OUTPUT_TOKENS
                )
            )
            localAiEngine = candidateEngine
            localAiConversation = conversation
        } catch (error: Throwable) {
            candidateEngine.close()
            throw error
        }
    }

    private fun loadLocalConversationHistory(currentPrompt: String?): List<Message> {
        val result = mutableListOf<Message>()
        val raw = prefs.getString("chat_history", null)
        if (!raw.isNullOrBlank()) {
            try {
                val history = JSONArray(raw)
                val messages = mutableListOf<Message>()
                for (i in 0 until history.length()) {
                    val line = history.optString(i).trim()
                    when {
                        line.startsWith("Kamu:") -> {
                            val content = line.removePrefix("Kamu:").trim()
                            if (content.isNotBlank()) messages.add(Message.user(content))
                        }
                        line.startsWith("JOKO-CHAN:") &&
                            !line.contains("sedang menyiapkan AI lokal") &&
                            !line.contains("AI lokal gagal disiapkan") &&
                            !line.contains("Chat AI online sedang dinonaktifkan") -> {
                            val content = line.removePrefix("JOKO-CHAN:").trim()
                            if (content.isNotBlank()) messages.add(Message.model(content))
                        }
                    }
                }
                result.addAll(messages.takeLast(10))
                // sendMessage(prompt) below sends the pending turn. If the chat
                // UI has already persisted that turn, remove the last matching
                // user message from the restored context to avoid duplication.
                if (!currentPrompt.isNullOrBlank()) {
                    val last = result.lastOrNull()
                    if (last?.role == com.google.ai.edge.litertlm.Role.USER &&
                        last.toString().trim() == currentPrompt.trim()
                    ) {
                        result.removeAt(result.lastIndex)
                    }
                }
            } catch (error: Exception) {
                Log.w(TAG, "Could not restore local model conversation history", error)
            }
        }

        if (result.none { it.role == com.google.ai.edge.litertlm.Role.USER }) {
            result.add(Message.user("Halo JOKO."))
            result.add(Message.model("Halo! Aku JOKO-CHAN. Ada yang ingin kamu bahas?"))
        }
        return result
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
                            }.onFailure { error -> Toast.makeText(this, "Login Google gagal: ${error.localizedMessage}", Toast.LENGTH_LONG).show() }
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
        localAiExecutor.execute {
            try {
                localAiConversation?.close()
                localAiConversation = null
            } catch (error: Exception) {
                Log.w(TAG, "Closing local conversation failed", error)
            }
            try {
                localAiEngine?.takeIf { it.isInitialized() }?.close()
                localAiEngine = null
            } catch (error: Exception) {
                Log.w(TAG, "Closing local AI engine failed", error)
            }
        }
        localAiExecutor.shutdown()
        super.onDestroy()
    }
}

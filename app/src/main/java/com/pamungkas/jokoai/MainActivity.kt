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
import java.io.IOException
import java.net.HttpURLConnection
import java.net.URL
import java.util.Locale
import java.util.concurrent.Executors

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
        private const val SAMBANOVA_MODEL = "gemini-3.5-flash-lite"
        private const val MAX_OUTPUT_TOKENS = 768
        private const val TAG = "JokoGeminiAI"
    }

    private lateinit var aiStatusLabel: TextView
    private val aiExecutor = Executors.newSingleThreadExecutor()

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
        if (chat.childCount == 0) addBubble("JOKO-CHAN: Halo! Aku JOKO-CHAN. Atur Gemini API Key di Pengaturan untuk mulai ngobrol online.")
        setAiStatus(if (GeminiSecretStore(this).hasToken()) "Gemini AI siap • Gemini API" else "AI online belum diatur • buka Pengaturan")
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
            text = "Gemini • online"
            textSize = 12f
            setTextColor(0xFFBDA8FF.toInt())
            setPadding(4, 8, 4, 2)
        }
        base.addView(aiStatusLabel, LinearLayout.LayoutParams(-1, -2))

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
            text = "Gemini • gemini-3.5-flash-lite\nGemini API tanpa metode pembayaran: maksimal 20 permintaan dan 200.000 token per hari per model. Model berstatus Preview untuk uji coba."
            textSize = 13f
            setPadding(0, 4, 0, 12)
        })

        box.addView(Button(this).apply {
            text = "Buka Dashboard Gemini"
            setOnClickListener {
                startActivity(Intent(Intent.ACTION_VIEW, Uri.parse("https://cloud.sambanova.ai/")))
            }
        })

        val apiTokenInput = EditText(this).apply {
            hint = "Tempel Gemini API Key"
            setSingleLine(true)
            inputType = android.text.InputType.TYPE_CLASS_TEXT or android.text.InputType.TYPE_TEXT_VARIATION_PASSWORD
        }
        box.addView(apiTokenInput)

        box.addView(TextView(this).apply {
            text = if (GeminiSecretStore(this@MainActivity).hasToken()) {
                "API Key sudah tersimpan terenkripsi. Kosongkan kolom untuk mempertahankan key lama."
            } else {
                "Key disimpan terenkripsi memakai Android Keystore. Jangan masukkan key ke GitHub atau bagikan ke siapa pun."
            }
            textSize = 12f
            setPadding(0, 6, 0, 6)
        })

        box.addView(Button(this).apply {
            text = "Hapus API Key"
            setOnClickListener {
                AlertDialog.Builder(this@MainActivity)
                    .setTitle("Hapus API Key?")
                    .setMessage("Key Gemini yang tersimpan akan dihapus dari perangkat.")
                    .setPositiveButton("Hapus") { _, _ ->
                        GeminiSecretStore(this@MainActivity).clear()
                        setAiStatus("API Key belum diatur")
                        Toast.makeText(this@MainActivity, "API Key Gemini dihapus.", Toast.LENGTH_SHORT).show()
                    }
                    .setNegativeButton("Batal", null)
                    .show()
            }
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

        val dialog = AlertDialog.Builder(this)
            .setTitle("Pengaturan JOKO")
            .setView(box)
            .setPositiveButton("Simpan pengaturan", null)
            .setNegativeButton("Tutup", null)
            .create()

        dialog.setOnShowListener {
            dialog.getButton(AlertDialog.BUTTON_POSITIVE).setOnClickListener {
                val newToken = apiTokenInput.text.toString().trim()
                val hasSavedToken = GeminiSecretStore(this).hasToken()
                if (newToken.isBlank() && !hasSavedToken) {
                    apiTokenInput.error = "Masukkan API Key Gemini."
                    return@setOnClickListener
                }
                try {
                    if (newToken.isNotBlank()) GeminiSecretStore(this).saveToken(newToken)
                    val selectedVoice = options.getOrNull(voiceSpinner.selectedItemPosition)?.voice
                    prefs.edit().apply {
                        if (selectedVoice == null) remove("tts_voice_name")
                        else putString("tts_voice_name", selectedVoice.name)
                        apply()
                    }
                    applyVoice()
                    setAiStatus("Gemini API Key tersimpan • siap digunakan")
                    Toast.makeText(this, "Pengaturan AI dan suara disimpan.", Toast.LENGTH_SHORT).show()
                    dialog.dismiss()
                } catch (_: Exception) {
                    Toast.makeText(this, "Gagal menyimpan API Key dengan aman. Coba lagi.", Toast.LENGTH_LONG).show()
                }
            }
        }
        dialog.show()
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
        if (requestInProgress) return
        val token = GeminiSecretStore(this).readToken()
        if (token.isNullOrBlank()) {
            setAiStatus("Gemini API Key belum diatur")
            addBubble("JOKO-CHAN: Masukkan Gemini API Key di Pengaturan untuk mulai ngobrol.")
            settingsDialog()
            return
        }

        val contents = JSONArray()
        val context = mutableListOf<JSONObject>()
        for (i in 0 until chat.childCount) {
            val line = (chat.getChildAt(i) as? TextView)?.text?.toString()?.trim().orEmpty()
            when {
                line.startsWith("Kamu:") -> {
                    val content = line.removePrefix("Kamu:").trim()
                    if (content.isNotBlank()) context.add(
                        JSONObject().put("role", "user")
                            .put("parts", JSONArray().put(JSONObject().put("text", content)))
                    )
                }
                line.startsWith("JOKO-CHAN:") -> {
                    val content = line.removePrefix("JOKO-CHAN:").trim()
                    if (content.isNotBlank() &&
                        !content.contains("API Key belum") &&
                        !content.contains("belum diatur") &&
                        !content.contains("gagal")
                    ) context.add(
                        JSONObject().put("role", "model")
                            .put("parts", JSONArray().put(JSONObject().put("text", content)))
                    )
                }
            }
        }
        val recent = context.takeLast(12).toMutableList()
        val last = recent.lastOrNull()
        if (last?.optString("role") != "user" ||
            last.optJSONArray("parts")?.optJSONObject(0)?.optString("text") != prompt
        ) {
            recent.add(JSONObject().put("role", "user")
                .put("parts", JSONArray().put(JSONObject().put("text", prompt))))
        }
        recent.forEach { contents.put(it) }

        val systemText = "Kamu adalah JOKO-CHAN, asisten AI pribadi yang ramah, ceria, dan cermat. " +
            "Gunakan bahasa Indonesia secara natural kecuali pengguna meminta bahasa lain. " +
            "Jawab langsung, jelas, terstruktur, dan sesuai konteks. Jangan mengarang fakta; jika tidak tahu, katakan tidak tahu. " +
            "Jika pertanyaan membutuhkan informasi terbaru dan kamu tidak memiliki akses web, jelaskan keterbatasan tersebut. " +
            "Jangan memberi panduan untuk tindakan berbahaya atau melanggar hukum."

        requestInProgress = true
        setAiUiBusy(true)
        setAiStatus("Menghubungkan ke Gemini...")
        aiExecutor.execute {
            var answer: String? = null
            var failure: String? = null
            try {
                answer = callGeminiChat(token, contents, systemText)
            } catch (error: Exception) {
                Log.e(TAG, "Gemini chat request failed", error)
                failure = error.message ?: "Kesalahan jaringan tidak diketahui."
            }
            runOnUiThread {
                requestInProgress = false
                setAiUiBusy(false)
                if (!answer.isNullOrBlank()) {
                    setAiStatus("Online • Gemini gemini-3.5-flash-lite")
                    addBubble("JOKO-CHAN: $answer")
                    if (voiceOn && !isFinishing && ::tts.isInitialized) {
                        try {
                            tts.speak(answer, TextToSpeech.QUEUE_FLUSH, null, "joko-answer")
                        } catch (error: Exception) {
                            Log.w(TAG, "TTS playback failed", error)
                        }
                    }
                } else {
                    setAiStatus("Gemini belum dapat dijangkau")
                    addBubble("JOKO-CHAN: " + (failure ?: "Permintaan gagal. Coba lagi."))
                }
            }
        }
    }

    private fun callGeminiChat(token: String, contents: JSONArray, systemText: String): String {
        val endpoint = "https://generativelanguage.googleapis.com/v1beta/models/gemini-3.5-flash-lite:streamGenerateContent?alt=sse"
        val connection = (URL(endpoint).openConnection() as HttpURLConnection).apply {
            requestMethod = "POST"
            connectTimeout = 30000
            readTimeout = 90000
            doOutput = true
            setRequestProperty("x-goog-api-key", token)
            setRequestProperty("Content-Type", "application/json; charset=utf-8")
            setRequestProperty("Accept", "text/event-stream")
        }
        try {
            val body = JSONObject()
                .put("systemInstruction", JSONObject().put("parts", JSONArray().put(JSONObject().put("text", systemText))))
                .put("contents", contents)
                .put("generationConfig", JSONObject()
                    .put("temperature", 0.7)
                    .put("maxOutputTokens", 768))
                .toString()

            connection.outputStream.use { output ->
                output.write(body.toByteArray(Charsets.UTF_8))
            }
            val statusCode = connection.responseCode
            val stream = if (statusCode in 200..299) connection.inputStream else connection.errorStream
            val responseText = stream?.bufferedReader(Charsets.UTF_8)?.use { it.readText() }.orEmpty()
            if (statusCode !in 200..299) {
                val detail = try {
                    JSONObject(responseText).optJSONObject("error")?.optString("message")
                } catch (_: Exception) { null }
                when (statusCode) {
                    400 -> throw IOException("Permintaan Gemini tidak valid: ${detail ?: "periksa model dan isi pesan."}")
                    401, 403 -> throw IOException("Gemini menolak API Key atau akses model. Periksa key di Pengaturan.")
                    404 -> throw IOException("Model gemini-3.5-flash-lite tidak tersedia untuk API key/proyek ini.")
                    429 -> throw IOException("Kuota atau batas permintaan Gemini tercapai. Coba lagi nanti.")
                    else -> throw IOException("Gemini mengembalikan HTTP $statusCode: ${detail ?: "permintaan gagal"}")
                }
            }

            val answer = StringBuilder()
            responseText.lineSequence().forEach { line ->
                val data = line.trim()
                if (!data.startsWith("data:")) return@forEach
                val payload = data.removePrefix("data:").trim()
                if (payload.isBlank() || payload == "[DONE]") return@forEach
                try {
                    val parts = JSONObject(payload)
                        .optJSONArray("candidates")
                        ?.optJSONObject(0)
                        ?.optJSONObject("content")
                        ?.optJSONArray("parts")
                    if (parts != null) {
                        for (i in 0 until parts.length()) {
                            val text = parts.optJSONObject(i)?.optString("text").orEmpty()
                            if (text.isNotBlank()) answer.append(text)
                        }
                    }
                } catch (error: Exception) {
                    Log.w(TAG, "Skipping malformed Gemini SSE event", error)
                }
            }
            return answer.toString().trim().ifBlank {
                throw IOException("Respons Gemini kosong. Coba kirim pesan lagi.")
            }
        } finally {
            connection.disconnect()
        }
    }

    private fun setAiUiBusy(busy: Boolean) {
        if (::sendButton.isInitialized) sendButton.isEnabled = !busy
        if (::speechButton.isInitialized) speechButton.isEnabled = !busy
    }

    private fun setAiStatus(message: String) {
        runOnUiThread {
            if (::aiStatusLabel.isInitialized && !isFinishing) aiStatusLabel.text = message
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
        aiExecutor.shutdownNow()
        super.onDestroy()
    }
}

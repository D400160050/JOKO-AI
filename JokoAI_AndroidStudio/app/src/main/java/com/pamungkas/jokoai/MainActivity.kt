package com.pamungkas.jokoai

import android.app.Activity
import android.app.AlertDialog
import android.content.Intent
import android.net.Uri
import android.os.Bundle
import android.provider.Settings
import android.speech.RecognizerIntent
import android.speech.tts.TextToSpeech
import android.view.Gravity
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
    private lateinit var input: EditText
    private lateinit var tts: TextToSpeech
    private val prefs by lazy { getSharedPreferences("joko", MODE_PRIVATE) }
    private var voiceOn = true
    private var textOn = true

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        tts = TextToSpeech(this, this)
        voiceOn = prefs.getBoolean("voice", true)
        textOn = prefs.getBoolean("text", true)
        buildUi()
    }

    private fun buildUi() {
        val base = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            setPadding(22, 18, 22, 16)
            setBackgroundColor(0xFF130D27.toInt())
        }
        val title = TextView(this).apply {
            text = "💜 JOKO AI  •  JOKO-CHAN"
            textSize = 23f; setTextColor(0xFFFFFFFF.toInt())
        }
        base.addView(title)
        val subtitle = TextView(this).apply {
            text = "Asisten pribadi • Prototype 0.1"
            textSize = 13f; setTextColor(0xFFBDA8FF.toInt())
        }
        base.addView(subtitle)
        val character = ImageView(this).apply {
            setImageResource(R.drawable.joko_character)
            scaleType = ImageView.ScaleType.FIT_CENTER
        }
        base.addView(character, LinearLayout.LayoutParams(-1, 0, 2f))
        val controls = LinearLayout(this).apply { orientation = LinearLayout.HORIZONTAL }
        val voice = Button(this).apply { text = if (voiceOn) "Voice: ON" else "Voice: OFF"; setOnClickListener {
            voiceOn = !voiceOn; prefs.edit().putBoolean("voice", voiceOn).apply()
            text = if (voiceOn) "Voice: ON" else "Voice: OFF"
        } }
        val text = Button(this).apply { text = if (textOn) "Chat: ON" else "Chat: OFF"; setOnClickListener {
            textOn = !textOn; prefs.edit().putBoolean("text", textOn).apply()
            text = if (textOn) "Chat: ON" else "Chat: OFF"
            input.visibility = if (textOn) View.VISIBLE else View.GONE
        } }
        val settings = Button(this).apply { text = "Pengaturan"; setOnClickListener { settingsDialog() } }
        controls.addView(voice, LinearLayout.LayoutParams(0, -2, 1f))
        controls.addView(text, LinearLayout.LayoutParams(0, -2, 1f))
        controls.addView(settings, LinearLayout.LayoutParams(0, -2, 1f))
        base.addView(controls)
        chat = LinearLayout(this).apply { orientation = LinearLayout.VERTICAL }
        val scroll = ScrollView(this).apply { addView(chat) }
        base.addView(scroll, LinearLayout.LayoutParams(-1, 0, 1f))
        input = EditText(this).apply {
            hint = "Ketik pesan ke JOKO..."
            setTextColor(0xFFFFFFFF.toInt()); setHintTextColor(0xFFBDA8FF.toInt())
            setBackgroundColor(0xFF30234C.toInt())
            visibility = if (textOn) View.VISIBLE else View.GONE
        }
        base.addView(input)
        val row = LinearLayout(this).apply { orientation = LinearLayout.HORIZONTAL }
        row.addView(Button(this).apply { text = "Kirim"; setOnClickListener { val s=input.text.toString().trim(); if(s.isNotEmpty()) { addBubble("Kamu: $s"); input.setText(""); askAI(s) } } }, LinearLayout.LayoutParams(0,-2,1f))
        row.addView(Button(this).apply { text = "🎙 Bicara"; setOnClickListener { startSpeech() } }, LinearLayout.LayoutParams(0,-2,1f))
        base.addView(row)
        base.addView(Button(this).apply { text = "Tampilkan JOKO mengambang"; setOnClickListener { startCompanion() } })
        setContentView(base)
        addBubble("JOKO-CHAN: Halo! Aku JOKO. Masukkan API key OpenAI di Pengaturan untuk mengaktifkan jawaban AI.")
    }

    private fun addBubble(s: String) {
        runOnUiThread {
            chat.addView(TextView(this).apply {
                text = s; textSize = 15f; setTextColor(0xFFFFFFFF.toInt())
                setPadding(12,10,12,10)
            })
        }
    }

    private fun settingsDialog() {
        val box = LinearLayout(this).apply { orientation=LinearLayout.VERTICAL; setPadding(20,8,20,0) }
        val key = EditText(this).apply { hint="OpenAI API key"; setText(prefs.getString("api_key","") ?: "") }
        box.addView(key)
        val voices = Spinner(this).apply {
            adapter = ArrayAdapter(this@MainActivity, android.R.layout.simple_spinner_dropdown_item,
                listOf("Suara perempuan", "Suara laki-laki", "Suara sistem"))
            setSelection(prefs.getInt("voice_profile",0))
        }
        box.addView(TextView(this).apply { text="Profil suara (mengikuti suara TTS yang tersedia di HP)" })
        box.addView(voices)
        AlertDialog.Builder(this).setTitle("Pengaturan JOKO")
            .setView(box)
            .setPositiveButton("Simpan") { _, _ ->
                prefs.edit().putString("api_key",key.text.toString().trim())
                    .putInt("voice_profile",voices.selectedItemPosition).apply()
                applyVoice()
            }.setNegativeButton("Batal",null).show()
    }

    private fun applyVoice() {
        val profile = prefs.getInt("voice_profile",0)
        val available = tts.voices?.filter { it.locale.language == "id" } ?: emptyList()
        val chosen = available.getOrNull(profile) ?: available.firstOrNull()
        if (chosen != null) tts.voice = chosen
        else tts.language = Locale("id","ID")
    }

    private fun askAI(prompt: String) {
        val key = prefs.getString("api_key","") ?: ""
        if (key.isBlank()) { addBubble("JOKO-CHAN: API key belum diisi. Buka Pengaturan untuk mengaturnya."); return }
        addBubble("JOKO-CHAN: Sebentar ya, aku sedang berpikir...")
        thread {
            try {
                val conn = (URL("https://api.openai.com/v1/chat/completions").openConnection() as HttpURLConnection)
                conn.requestMethod = "POST"; conn.connectTimeout=20000; conn.readTimeout=30000
                conn.setRequestProperty("Authorization","Bearer $key")
                conn.setRequestProperty("Content-Type","application/json")
                conn.doOutput=true
                val body = JSONObject().put("model","gpt-4o-mini")
                    .put("messages", JSONArray().put(JSONObject().put("role","system").put("content","Kamu adalah JOKO, asisten pribadi ramah yang berbicara bahasa Indonesia. Jawab ringkas dan jelas."))
                    .put(JSONObject().put("role","user").put("content",prompt))).toString()
                conn.outputStream.use { it.write(body.toByteArray()) }
                val response = (if(conn.responseCode in 200..299) conn.inputStream else conn.errorStream).bufferedReader().readText()
                val json = JSONObject(response)
                val answer = json.optJSONArray("choices")?.optJSONObject(0)?.optJSONObject("message")?.optString("content")
                    ?: "Maaf, ada masalah saat menghubungi layanan AI."
                addBubble("JOKO-CHAN: $answer")
                if (voiceOn) runOnUiThread { tts.speak(answer, TextToSpeech.QUEUE_FLUSH, null, "joko-answer") }
                conn.disconnect()
            } catch (e: Exception) { addBubble("JOKO-CHAN: Koneksi gagal: ${e.message}") }
        }
    }

    private fun startSpeech() {
        if (!voiceOn) { addBubble("Aktifkan Voice di atas dulu."); return }
        try {
            val i = Intent(RecognizerIntent.ACTION_RECOGNIZE_SPEECH).apply {
                putExtra(RecognizerIntent.EXTRA_LANGUAGE_MODEL,RecognizerIntent.LANGUAGE_MODEL_FREE_FORM)
                putExtra(RecognizerIntent.EXTRA_LANGUAGE,"id-ID")
                putExtra(RecognizerIntent.EXTRA_PROMPT,"Bicara dengan JOKO")
            }
            startActivityForResult(i,77)
        } catch (_: Exception) { addBubble("Fitur pengenalan suara tidak tersedia di perangkat ini.") }
    }

    @Deprecated("Deprecated in Android")
    override fun onActivityResult(requestCode:Int,resultCode:Int,data:Intent?) {
        super.onActivityResult(requestCode,resultCode,data)
        if(requestCode==77 && resultCode==RESULT_OK) {
            val s=data?.getStringArrayListExtra(RecognizerIntent.EXTRA_RESULTS)?.firstOrNull()
            if(!s.isNullOrBlank()) { addBubble("Kamu: $s"); askAI(s) }
        }
    }

    private fun startCompanion() {
        if (!Settings.canDrawOverlays(this)) {
            startActivity(Intent(Settings.ACTION_MANAGE_OVERLAY_PERMISSION, Uri.parse("package:$packageName")))
            Toast.makeText(this,"Izinkan tampil di atas aplikasi lain, lalu tekan tombol lagi.",Toast.LENGTH_LONG).show()
            return
        }
        startService(Intent(this, CompanionService::class.java))
        Toast.makeText(this,"JOKO companion dimulai. Hentikan dari notifikasi atau Pengaturan.",Toast.LENGTH_LONG).show()
    }

    override fun onInit(status:Int) { if(status==TextToSpeech.SUCCESS) applyVoice() }
    override fun onDestroy() { tts.stop(); tts.shutdown(); super.onDestroy() }
}

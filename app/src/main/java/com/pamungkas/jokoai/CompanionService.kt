package com.pamungkas.jokoai

import android.app.*
import android.content.Context
import android.content.Intent
import android.graphics.PixelFormat
import android.os.Build
import android.os.IBinder
import android.view.*
import android.widget.*

class CompanionService : Service() {
    private var windowManager: WindowManager? = null
    private var overlay: View? = null
    private var characterRenderer: CharacterRenderer? = null
    private var characterStateController: CharacterStateController? = null

    override fun onCreate() {
        super.onCreate()
        val channelId = "joko_companion"
        if (Build.VERSION.SDK_INT >= 26) {
            val manager = getSystemService(NotificationManager::class.java)
            manager.createNotificationChannel(NotificationChannel(channelId, "JOKO Companion", NotificationManager.IMPORTANCE_LOW))
        }
        val stopIntent = PendingIntent.getService(
            this, 1, Intent(this, CompanionService::class.java).setAction(ACTION_STOP),
            PendingIntent.FLAG_UPDATE_CURRENT or if (Build.VERSION.SDK_INT >= 23) PendingIntent.FLAG_IMMUTABLE else 0
        )
        val openIntent = PendingIntent.getActivity(
            this, 2, Intent(this, MainActivity::class.java),
            PendingIntent.FLAG_UPDATE_CURRENT or if (Build.VERSION.SDK_INT >= 23) PendingIntent.FLAG_IMMUTABLE else 0
        )
        val notification = if (Build.VERSION.SDK_INT >= 26) Notification.Builder(this, channelId)
            .setContentTitle("JOKO-CHAN aktif").setContentText("Ketuk untuk membuka JOKO AI")
            .setSmallIcon(android.R.drawable.ic_dialog_info).setContentIntent(openIntent).setOngoing(true)
            .addAction(Notification.Action.Builder(null, "Hentikan", stopIntent).build()).build()
        else Notification.Builder(this).setContentTitle("JOKO-CHAN aktif")
            .setSmallIcon(android.R.drawable.ic_dialog_info).setContentIntent(openIntent).setOngoing(true)
            .addAction(android.R.drawable.ic_menu_close_clear_cancel, "Hentikan", stopIntent).build()
        startForeground(10, notification)
        showOverlay()
    }

    private fun showOverlay() {
        windowManager = getSystemService(Context.WINDOW_SERVICE) as WindowManager
        val container = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            setPadding(6, 6, 6, 6)
            setBackgroundColor(0xCC21163A.toInt())
        }
        val close = TextView(this).apply {
            text = "✕"; textSize = 18f; gravity = Gravity.END
            setTextColor(0xFFFFFFFF.toInt()); setPadding(8, 2, 8, 2)
            setOnClickListener {
                getSharedPreferences("joko", MODE_PRIVATE).edit().putBoolean("companion_enabled", false).apply()
                stopSelf()
            }
        }
        val image = ImageView(this)
        characterRenderer = ImageCharacterRenderer().also { it.attach(image) }
        characterStateController = CharacterStateController { state -> characterRenderer?.setState(state) }
        container.addView(close, LinearLayout.LayoutParams(-1, -2))
        container.addView(image, LinearLayout.LayoutParams(-1, 0, 1f))
        val windowType = if (Build.VERSION.SDK_INT >= 26) WindowManager.LayoutParams.TYPE_APPLICATION_OVERLAY else WindowManager.LayoutParams.TYPE_PHONE
        val params = WindowManager.LayoutParams(220, 280, windowType, WindowManager.LayoutParams.FLAG_NOT_FOCUSABLE, PixelFormat.TRANSLUCENT)
        val resizeRow = LinearLayout(this).apply {
            orientation = LinearLayout.HORIZONTAL
            gravity = Gravity.CENTER
        }
        fun resizeControl(label: String, delta: Int): TextView = TextView(this).apply {
            text = label
            textSize = 20f
            gravity = Gravity.CENTER
            setTextColor(0xFFFFFFFF.toInt())
            setPadding(20, 4, 20, 4)
            contentDescription = if (delta < 0) "Perkecil karakter" else "Perbesar karakter"
            setOnClickListener {
                params.width = (params.width + delta).coerceIn(160, 360)
                params.height = (params.height + delta).coerceIn(210, 440)
                try { windowManager?.updateViewLayout(container, params) } catch (_: Exception) { }
            }
        }
        resizeRow.addView(resizeControl("−", -30))
        resizeRow.addView(resizeControl("+", 30))
        container.addView(resizeRow, LinearLayout.LayoutParams(-1, -2))
        overlay = container
        params.gravity = Gravity.TOP or Gravity.END
        params.x = 16; params.y = 180
        // Drag only the character image so the close button remains reliably clickable.
        image.setOnTouchListener(object : View.OnTouchListener {
            private var startX = 0f
            private var startY = 0f
            private var originalX = 0
            private var originalY = 0
            private var moved = false
            override fun onTouch(view: View, event: MotionEvent): Boolean {
                when (event.action) {
                    MotionEvent.ACTION_DOWN -> {
                        startX = event.rawX; startY = event.rawY
                        originalX = params.x; originalY = params.y
                        moved = false
                        return true
                    }
                    MotionEvent.ACTION_MOVE -> {
                        if (kotlin.math.abs(event.rawX - startX) > 12f || kotlin.math.abs(event.rawY - startY) > 12f) moved = true
                        params.x = originalX - (event.rawX - startX).toInt()
                        params.y = originalY + (event.rawY - startY).toInt()
                        try { windowManager?.updateViewLayout(container, params) } catch (_: Exception) { }
                        return true
                    }
                    MotionEvent.ACTION_UP -> {
                        if (!moved) {
                            val open = Intent(this@CompanionService, MainActivity::class.java).apply {
                                addFlags(Intent.FLAG_ACTIVITY_NEW_TASK or Intent.FLAG_ACTIVITY_SINGLE_TOP)
                            }
                            startActivity(open)
                        }
                        return true
                    }
                    MotionEvent.ACTION_CANCEL -> return true
                }
                return false
            }
        })
        windowManager?.addView(container, params)
    }

    override fun onStartCommand(intent: Intent?, flags: Int, startId: Int): Int {
        when (intent?.action) {
            ACTION_STOP -> {
                getSharedPreferences("joko", MODE_PRIVATE).edit().putBoolean("companion_enabled", false).apply()
                stopSelf()
                return START_NOT_STICKY
            }
            ACTION_SET_STATE -> {
                val stateName = intent.getStringExtra(EXTRA_STATE)
                val next = runCatching { CharacterState.valueOf(stateName ?: "IDLE") }.getOrDefault(CharacterState.IDLE)
                characterStateController?.setState(next)
            }
        }
        return START_STICKY
    }

    override fun onTaskRemoved(rootIntent: Intent?) {
        // The companion is intentionally independent from the launcher activity task.
        super.onTaskRemoved(rootIntent)
    }

    override fun onDestroy() {
        getSharedPreferences("joko", MODE_PRIVATE).edit().putBoolean("companion_enabled", false).apply()
        try { overlay?.let { windowManager?.removeView(it) } } catch (_: Exception) { }
        overlay = null
        characterRenderer?.dispose()
        characterRenderer = null
        characterStateController = null
        stopForeground(true)
        super.onDestroy()
    }

    override fun onBind(intent: Intent?): IBinder? = null

    companion object {
        private const val ACTION_STOP = "com.pamungkas.jokoai.STOP_COMPANION"
        const val ACTION_SET_STATE = "com.pamungkas.jokoai.SET_CHARACTER_STATE"
        const val EXTRA_STATE = "character_state"
    }
}

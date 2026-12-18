package com.pamungkas.jokoai

import android.Manifest
import android.app.Notification
import android.app.NotificationChannel
import android.app.NotificationManager
import android.app.PendingIntent
import android.app.Service
import android.content.Intent
import android.content.pm.PackageManager
import android.os.Build
import android.os.IBinder
import android.util.Log

/**
 * Owns the microphone exclusively while the user has explicitly enabled
 * wake-word mode. Ambient audio is processed locally by the detector.
 */
class WakeWordService : Service(), WakeWordDetector.Listener {
    private var detector: WakeWordDetector? = null
    private var status = WakeWordStatus.STOPPED

    override fun onCreate() {
        super.onCreate()
        createNotificationChannel()
    }

    override fun onStartCommand(intent: Intent?, flags: Int, startId: Int): Int {
        when (intent?.action ?: ACTION_START) {
            ACTION_START -> startListening()
            ACTION_PAUSE -> pauseListening()
            ACTION_STOP -> {
                stopListening()
                stopSelf()
            }
        }
        return START_NOT_STICKY
    }

    private fun startListening() {
        if (checkSelfPermission(Manifest.permission.RECORD_AUDIO) != PackageManager.PERMISSION_GRANTED) {
            publishStatus(WakeWordStatus.PERMISSION_REQUIRED)
            stopSelf()
            return
        }

        // Android 14+ requires the microphone FGS type to be declared and
        // supplied when promoting this user-started service to foreground.
        val notification = buildNotification("Menyiapkan deteksi Hai JOKO...")
        try {
            if (Build.VERSION.SDK_INT >= 29) {
                startForeground(NOTIFICATION_ID, notification,
                    android.content.pm.ServiceInfo.FOREGROUND_SERVICE_TYPE_MICROPHONE)
            } else {
                startForeground(NOTIFICATION_ID, notification)
            }
        } catch (error: Exception) {
            Log.e(TAG, "Unable to promote microphone service to foreground", error)
            publishStatus(WakeWordStatus.ERROR)
            stopSelf()
            return
        }

        publishStatus(WakeWordStatus.STARTING)
        detector?.release()
        detector = OpenWakeWordDetector(applicationContext).also { it.prepare(this) }
        if (status == WakeWordStatus.MODEL_MISSING || status == WakeWordStatus.ERROR) {
            // Never leave an empty foreground service running when the model is absent.
            detector?.release()
            detector = null
            stopForeground(true)
            stopSelf()
            return
        }
        // The current upstream runtime exposes no positive callback for model-load
        // or AudioRecord startup. Stay in STARTING instead of claiming LISTENING.
        updateNotification("Menunggu deteksi pertama • kesiapan mikrofon belum terverifikasi")
        detector?.start()
    }

    private fun pauseListening() {
        detector?.stop()
        updateNotification("Hai JOKO dijeda • mikrofon tidak digunakan")
        publishStatus(WakeWordStatus.PAUSED)
    }

    private fun stopListening() {
        detector?.release()
        detector = null
        publishStatus(WakeWordStatus.STOPPED)
        stopForeground(true)
    }

    override fun onListeningStarted() {
        publishStatus(WakeWordStatus.LISTENING)
        updateNotification("Hai JOKO aktif • mikrofon terverifikasi")
    }

    override fun onWakeWordDetected() {
        // Release microphone before handing control to the user-facing app.
        detector?.stop()
        updateNotification("Hai JOKO terdeteksi • ketuk notifikasi untuk berbicara")
        publishStatus(WakeWordStatus.DETECTED)
    }

    override fun onDetectorError(message: String) {
        Log.e(TAG, message)
        val missing = message.contains("belum tersedia", ignoreCase = true) ||
            message.contains("Periksa model", ignoreCase = true)
        detector?.release()
        detector = null
        publishStatus(if (missing) WakeWordStatus.MODEL_MISSING else WakeWordStatus.ERROR)
        updateNotification(if (missing) "Model Hai JOKO belum tersedia" else "Deteksi Hai JOKO mengalami kendala")
        stopForeground(true)
        stopSelf()
    }

    private fun publishStatus(next: WakeWordStatus) {
        status = next
        getSharedPreferences(PREFS, MODE_PRIVATE).edit()
            .putString(KEY_STATUS, next.name).apply()
    }

    private fun createNotificationChannel() {
        if (Build.VERSION.SDK_INT >= 26) {
            val manager = getSystemService(NotificationManager::class.java)
            manager.createNotificationChannel(NotificationChannel(
                CHANNEL_ID, "JOKO • Deteksi suara", NotificationManager.IMPORTANCE_LOW
            ))
        }
    }

    private fun buildNotification(message: String): Notification {
        val openApp = PendingIntent.getActivity(
            this, 410, Intent(this, MainActivity::class.java)
                .addFlags(Intent.FLAG_ACTIVITY_SINGLE_TOP or Intent.FLAG_ACTIVITY_CLEAR_TOP),
            PendingIntent.FLAG_UPDATE_CURRENT or
                (if (Build.VERSION.SDK_INT >= 23) PendingIntent.FLAG_IMMUTABLE else 0)
        )
        val pause = PendingIntent.getService(
            this, 411, Intent(this, WakeWordService::class.java).setAction(ACTION_PAUSE),
            PendingIntent.FLAG_UPDATE_CURRENT or
                (if (Build.VERSION.SDK_INT >= 23) PendingIntent.FLAG_IMMUTABLE else 0)
        )
        val stop = PendingIntent.getService(
            this, 412, Intent(this, WakeWordService::class.java).setAction(ACTION_STOP),
            PendingIntent.FLAG_UPDATE_CURRENT or
                (if (Build.VERSION.SDK_INT >= 23) PendingIntent.FLAG_IMMUTABLE else 0)
        )
        val builder = if (Build.VERSION.SDK_INT >= 26) Notification.Builder(this, CHANNEL_ID)
            else Notification.Builder(this)
        builder.setSmallIcon(android.R.drawable.ic_lock_silent_mode_off)
            .setContentTitle("JOKO AI • Hai JOKO")
            .setContentText(message)
            .setContentIntent(openApp)
            .setOngoing(true)
            .addAction(android.R.drawable.ic_media_pause, "Jeda", pause)
            .addAction(android.R.drawable.ic_menu_close_clear_cancel, "Berhenti", stop)
        return builder.build()
    }

    private fun updateNotification(message: String) {
        getSystemService(NotificationManager::class.java)
            .notify(NOTIFICATION_ID, buildNotification(message))
    }

    override fun onDestroy() {
        detector?.release()
        detector = null
        if (status != WakeWordStatus.MODEL_MISSING && status != WakeWordStatus.ERROR) {
            publishStatus(WakeWordStatus.STOPPED)
        }
        super.onDestroy()
    }

    override fun onBind(intent: Intent?): IBinder? = null

    companion object {
        const val ACTION_START = "com.pamungkas.jokoai.WAKE_START"
        const val ACTION_PAUSE = "com.pamungkas.jokoai.WAKE_PAUSE"
        const val ACTION_STOP = "com.pamungkas.jokoai.WAKE_STOP"
        const val KEY_STATUS = "wake_word_status"
        private const val PREFS = "joko"
        private const val CHANNEL_ID = "joko_wake_word"
        private const val NOTIFICATION_ID = 42
        private const val TAG = "WakeWordService"
    }
}

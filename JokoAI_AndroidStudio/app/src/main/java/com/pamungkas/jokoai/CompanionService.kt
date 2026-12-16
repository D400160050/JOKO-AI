package com.pamungkas.jokoai

import android.app.*
import android.content.Context
import android.content.Intent
import android.graphics.PixelFormat
import android.os.Build
import android.os.IBinder
import android.view.*
import android.widget.ImageView

class CompanionService : Service() {
    private var windowManager: WindowManager? = null
    private var view: View? = null
    override fun onCreate() {
        super.onCreate()
        val channel = "joko_companion"
        if (Build.VERSION.SDK_INT >= 26) {
            val nm=getSystemService(NotificationManager::class.java)
            nm.createNotificationChannel(NotificationChannel(channel,"JOKO Companion",NotificationManager.IMPORTANCE_LOW))
        }
        val notification = if(Build.VERSION.SDK_INT>=26)
            Notification.Builder(this,channel).setContentTitle("JOKO-CHAN aktif")
                .setContentText("Karakter pendamping sedang ditampilkan")
                .setSmallIcon(android.R.drawable.ic_dialog_info).build()
        else Notification.Builder(this).setContentTitle("JOKO-CHAN aktif")
            .setSmallIcon(android.R.drawable.ic_dialog_info).build()
        startForeground(10,notification)
        windowManager=getSystemService(Context.WINDOW_SERVICE) as WindowManager
        val img=ImageView(this).apply { setImageResource(R.drawable.joko_character); scaleType=ImageView.ScaleType.FIT_CENTER }
        view=img
        val type=if(Build.VERSION.SDK_INT>=26) WindowManager.LayoutParams.TYPE_APPLICATION_OVERLAY else WindowManager.LayoutParams.TYPE_PHONE
        val params=WindowManager.LayoutParams(220,280,type,WindowManager.LayoutParams.FLAG_NOT_FOCUSABLE,PixelFormat.TRANSLUCENT)
        params.gravity=Gravity.TOP or Gravity.END; params.x=16; params.y=180
        img.setOnTouchListener(object: View.OnTouchListener {
            var sx=0f; var sy=0f; var ox=0; var oy=0
            override fun onTouch(v:View,e:android.view.MotionEvent):Boolean {
                when(e.action) {
                    MotionEvent.ACTION_DOWN -> { sx=e.rawX; sy=e.rawY; ox=params.x; oy=params.y; return true }
                    MotionEvent.ACTION_MOVE -> { params.x=ox-(e.rawX-sx).toInt(); params.y=oy+(e.rawY-sy).toInt(); windowManager?.updateViewLayout(img,params); return true }
                }; return true
            }
        })
        windowManager?.addView(img,params)
    }
    override fun onStartCommand(intent:Intent?,flags:Int,startId:Int)=START_STICKY
    override fun onDestroy() { try { if(view!=null) windowManager?.removeView(view) } catch (_:Exception) {}; view=null; super.onDestroy() }
    override fun onBind(intent:Intent?):IBinder?=null
}

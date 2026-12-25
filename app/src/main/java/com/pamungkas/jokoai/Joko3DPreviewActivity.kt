package com.pamungkas.jokoai

import android.app.Activity
import android.content.Intent
import android.graphics.Color
import android.net.Uri
import android.os.Bundle
import android.os.SystemClock
import android.util.Log
import android.view.Choreographer
import android.view.Gravity
import android.view.SurfaceView
import android.widget.ArrayAdapter
import android.widget.Button
import android.widget.LinearLayout
import android.widget.Spinner
import android.widget.TextView
import com.google.android.filament.IndirectLight
import com.google.android.filament.EntityManager
import com.google.android.filament.LightManager
import com.google.android.filament.Skybox
import com.google.android.filament.utils.ModelViewer
import com.google.android.filament.utils.Manipulator
import com.google.android.filament.utils.Utils
import java.io.File
import java.io.FileOutputStream
import java.io.IOException
import java.nio.ByteBuffer
import java.nio.ByteOrder

/**
 * Standalone Filament preview for the JOKO-CHAN GLB.
 *
 * ModelViewer owns the SurfaceView lifecycle and destroys itself when that
 * SurfaceView detaches. Do not call destroy() a second time from this Activity.
 */
class Joko3DPreviewActivity : Activity() {

    companion object {
        private const val TAG = "Joko3DPreview"
        private const val REQUEST_OPEN_GLB = 4120
        private const val MODEL_FILE_NAME = "joko-chan-v82-face-frame-hugging.glb"
        private const val BUNDLED_MODEL_PATH = "models/$MODEL_FILE_NAME"
        private const val MAX_MODEL_BYTES = 80L * 1024L * 1024L

        init {
            Utils.init()
        }
    }

    private lateinit var surfaceView: SurfaceView
    private lateinit var statusView: TextView
    private lateinit var animationSpinner: Spinner
    private lateinit var playButton: Button

    private var modelViewer: ModelViewer? = null
    private var frameLoopActive = false
    private var playbackEnabled = true
    private var selectedAnimationIndex = 0
    private var animationStartNanos = 0L
    private var loading = false
    private var firstFrameRendered = false
    private var resourcesReady = false
    private var currentModelName = ""
    private var rendererWaitStartedAt = 0L

    private val frameCallback = object : Choreographer.FrameCallback {
        override fun doFrame(frameTimeNanos: Long) {
            if (!frameLoopActive) return

            val viewer = modelViewer
            if (viewer != null) {
                try {
                    applySelectedAnimation(viewer, frameTimeNanos)
                    val rendered = viewer.render(frameTimeNanos)
                    if (rendered && !firstFrameRendered) {
                        firstFrameRendered = true
                        Log.i(TAG, "First Filament frame rendered.")
                        showStatus("Render aktif • memuat model...")
                    }
                    if (rendered && !resourcesReady && viewer.progress >= 1.0f) {
                        resourcesReady = true
                        Log.i(TAG, "Filament resources ready for $currentModelName.")
                        showStatus("Model siap: $currentModelName")
                    }
                    if (!rendered && !firstFrameRendered &&
                        SystemClock.uptimeMillis() - rendererWaitStartedAt > 6000L
                    ) {
                        showStatus("Menunggu Surface/GPU siap. Coba tutup layar ini lalu buka lagi.")
                        rendererWaitStartedAt = SystemClock.uptimeMillis()
                    }
                } catch (error: Throwable) {
                    Log.e(TAG, "Filament frame failed", error)
                    frameLoopActive = false
                    runOnUiThread {
                        showStatus("Renderer berhenti: ${error.localizedMessage ?: error.javaClass.simpleName}")
                        playButton.isEnabled = false
                        animationSpinner.isEnabled = false
                    }
                    return
                }
            }
            Choreographer.getInstance().postFrameCallback(this)
        }
    }

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        buildScreen()
        rendererWaitStartedAt = SystemClock.uptimeMillis()

        // The SurfaceView must have a measured size before ModelViewer is created.
        surfaceView.post {
            if (isFinishing || isDestroyed || modelViewer != null) return@post
            try {
                // JOKO-CHAN's local geometry uses Z-up / front=-Y, but its
                // JOKO_Root node rotates -90 degrees around X. After that node
                // transform the assembled character is Y-up / front=+Z.
                // ModelViewer.transformToUnitCube() centers the asset at (0,0,-4),
                // so use Filament's standard front camera looking from +Z.
                val frontCamera = Manipulator.Builder()
                    .targetPosition(0.0f, 0.0f, -4.0f)
                    .upVector(0.0f, 1.0f, 0.0f)
                    .orbitHomePosition(0.0f, 0.0f, 1.0f)
                    .viewport(
                        surfaceView.width.coerceAtLeast(1),
                        surfaceView.height.coerceAtLeast(1)
                    )
                    .fovDegrees(38.0f)
                    .build(Manipulator.Mode.ORBIT)

                val viewer = ModelViewer(surfaceView, manipulator = frontCamera)
                modelViewer = viewer

                // A flat skybox only colors the background. Add low-level diffuse
                // environment light as well so PBR materials are not left unlit.
                viewer.scene.skybox = Skybox.Builder()
                    .color(0.018f, 0.010f, 0.038f, 1.0f)
                    .build(viewer.engine)
                viewer.scene.indirectLight = IndirectLight.Builder()
                    .irradiance(
                        1,
                        floatArrayOf(0.282095f * 0.72f, 0.282095f * 0.78f, 0.282095f * 0.96f)
                    )
                    .intensity(35_000.0f)
                    .build(viewer.engine)

                // The character's front faces +Z. Add a soft frontal key light so
                // PBR skin, eyes, and metallic purple parts are visible even without
                // an external HDR environment map.
                val frontLight = EntityManager.get().create()
                LightManager.Builder(LightManager.Type.DIRECTIONAL)
                    .color(1.0f, 0.92f, 1.0f)
                    .intensity(85_000.0f)
                    .direction(0.0f, 0.0f, -1.0f)
                    .castShadows(false)
                    .build(viewer.engine, frontLight)
                viewer.scene.addEntity(frontLight)

                // A cool fill light keeps the side hair and outfit from disappearing
                // into the dark background while retaining the purple/cyan palette.
                val fillLight = EntityManager.get().create()
                LightManager.Builder(LightManager.Type.DIRECTIONAL)
                    .color(0.58f, 0.72f, 1.0f)
                    .intensity(32_000.0f)
                    .direction(0.45f, -0.25f, -0.86f)
                    .castShadows(false)
                    .build(viewer.engine, fillLight)
                viewer.scene.addEntity(fillLight)

                surfaceView.setOnTouchListener(viewer)
                Log.i(TAG, "ModelViewer initialized; surface=${surfaceView.width}x${surfaceView.height}")
                loadBundledOrSavedModel()
            } catch (error: Throwable) {
                Log.e(TAG, "Filament initialization failed", error)
                showStatus("Filament gagal diinisialisasi: ${error.localizedMessage ?: error.javaClass.simpleName}")
            }
        }
    }

    private fun buildScreen() {
        val root = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            setBackgroundColor(Color.rgb(18, 12, 34))
            setPadding(dp(12), dp(12), dp(12), dp(12))
        }

        root.addView(TextView(this).apply {
            text = "JOKO-CHAN 3D • Filament"
            textSize = 20f
            setTextColor(Color.WHITE)
            gravity = Gravity.CENTER_VERTICAL
        }, LinearLayout.LayoutParams(-1, dp(42)))

        statusView = TextView(this).apply {
            text = "Menyiapkan renderer 3D..."
            textSize = 13f
            setTextColor(Color.rgb(205, 190, 255))
            setPadding(dp(4), dp(4), dp(4), dp(8))
        }
        root.addView(statusView, LinearLayout.LayoutParams(-1, -2))

        surfaceView = SurfaceView(this).apply {
            setBackgroundColor(Color.rgb(10, 8, 20))
            contentDescription = "Pratinjau model 3D JOKO-CHAN. Geser untuk memutar kamera."
        }
        root.addView(surfaceView, LinearLayout.LayoutParams(-1, 0, 1f))

        animationSpinner = Spinner(this)
        root.addView(animationSpinner, LinearLayout.LayoutParams(-1, dp(48)))

        val actions = LinearLayout(this).apply {
            orientation = LinearLayout.HORIZONTAL
        }
        val chooseButton = Button(this).apply {
            text = "Pilih GLB v82"
            setOnClickListener { openModelPicker() }
        }
        playButton = Button(this).apply {
            text = "Jeda animasi"
            setOnClickListener {
                playbackEnabled = !playbackEnabled
                animationStartNanos = 0L
                text = if (playbackEnabled) "Jeda animasi" else "Putar animasi"
            }
        }
        actions.addView(chooseButton, LinearLayout.LayoutParams(0, -2, 1f))
        actions.addView(playButton, LinearLayout.LayoutParams(0, -2, 1f))
        root.addView(actions)

        root.addView(TextView(this).apply {
            text = "Geser model untuk memutar sudut pandang. Model disimpan di penyimpanan privat aplikasi."
            textSize = 11f
            setTextColor(Color.rgb(165, 151, 201))
            setPadding(dp(4), dp(6), dp(4), dp(2))
        }, LinearLayout.LayoutParams(-1, -2))

        setContentView(root)
        animationSpinner.adapter = ArrayAdapter(
            this,
            android.R.layout.simple_spinner_dropdown_item,
            listOf("Menunggu model...")
        )
        animationSpinner.isEnabled = false
        animationSpinner.onItemSelectedListener = object : android.widget.AdapterView.OnItemSelectedListener {
            override fun onNothingSelected(parent: android.widget.AdapterView<*>?) = Unit

            override fun onItemSelected(
                parent: android.widget.AdapterView<*>?,
                view: android.view.View?,
                position: Int,
                id: Long
            ) {
                val viewer = modelViewer ?: return
                val animator = viewer.animator ?: return
                if (position !in 0 until animator.animationCount) return

                selectedAnimationIndex = position
                animationStartNanos = 0L
                animator.applyAnimation(position, 0f)
                animator.updateBoneMatrices()
                showStatus("Animasi: ${animationSpinner.selectedItem}")
            }
        }
    }

    private fun loadBundledOrSavedModel() {
        val savedModel = File(filesDir, MODEL_FILE_NAME)
        if (savedModel.isFile && savedModel.length() > 0L) {
            loadModelFile(savedModel)
            return
        }

        try {
            assets.open(BUNDLED_MODEL_PATH).use { input ->
                savedModel.outputStream().use { output -> input.copyTo(output) }
            }
            loadModelFile(savedModel)
        } catch (_: IOException) {
            showStatus("Model v82 belum tersedia. Tekan 'Pilih GLB v82' untuk memilih file dari perangkat.")
        }
    }

    private fun openModelPicker() {
        if (loading) return
        val intent = Intent(Intent.ACTION_OPEN_DOCUMENT).apply {
            addCategory(Intent.CATEGORY_OPENABLE)
            type = "*/*"
            putExtra(Intent.EXTRA_MIME_TYPES, arrayOf("model/gltf-binary", "application/octet-stream"))
        }
        try {
            startActivityForResult(intent, REQUEST_OPEN_GLB)
        } catch (error: Exception) {
            showStatus("Pemilih file tidak dapat dibuka: ${error.localizedMessage}")
        }
    }

    @Deprecated("Deprecated Android callback retained for minSdk 26 compatibility.")
    override fun onActivityResult(requestCode: Int, resultCode: Int, data: Intent?) {
        super.onActivityResult(requestCode, resultCode, data)
        if (requestCode != REQUEST_OPEN_GLB || resultCode != RESULT_OK) return
        val uri = data?.data ?: return
        copySelectedModel(uri)
    }

    private fun copySelectedModel(uri: Uri) {
        if (loading) return
        loading = true
        showStatus("Menyalin dan memeriksa file GLB...")
        Thread {
            val destination = File(filesDir, MODEL_FILE_NAME)
            val temporary = File(filesDir, "$MODEL_FILE_NAME.tmp")
            try {
                contentResolver.openInputStream(uri)?.use { input ->
                    FileOutputStream(temporary).use { output ->
                        val buffer = ByteArray(64 * 1024)
                        var total = 0L
                        while (true) {
                            val read = input.read(buffer)
                            if (read < 0) break
                            total += read
                            if (total > MAX_MODEL_BYTES) {
                                throw IOException("Ukuran model melebihi batas 80 MB.")
                            }
                            output.write(buffer, 0, read)
                        }
                    }
                } ?: throw IOException("File tidak dapat dibaca.")

                if (!isGlbFile(temporary)) throw IOException("File yang dipilih bukan GLB yang valid.")
                if (destination.exists() && !destination.delete()) throw IOException("Model lama tidak dapat diganti.")
                if (!temporary.renameTo(destination)) throw IOException("Model tidak dapat disimpan.")
                val bytes = destination.readBytes()
                runOnUiThread { displayModel(bytes, destination.name) }
            } catch (error: Exception) {
                temporary.delete()
                runOnUiThread {
                    loading = false
                    showStatus("Gagal memuat model: ${error.localizedMessage ?: "kesalahan tidak diketahui"}")
                }
            }
        }.start()
    }

    private fun loadModelFile(file: File) {
        if (loading) return
        loading = true
        showStatus("Membaca ${file.name}...")
        Thread {
            try {
                if (!isGlbFile(file)) throw IOException("Header GLB tidak valid.")
                val bytes = file.readBytes()
                runOnUiThread { displayModel(bytes, file.name) }
            } catch (error: Exception) {
                runOnUiThread {
                    loading = false
                    showStatus("Model gagal dibaca: ${error.localizedMessage}")
                }
            }
        }.start()
    }

    private fun displayModel(bytes: ByteArray, displayName: String) {
        try {
            val viewer = modelViewer ?: throw IllegalStateException("Renderer belum siap.")
            val directBuffer = ByteBuffer.allocateDirect(bytes.size).order(ByteOrder.nativeOrder())
            directBuffer.put(bytes)
            directBuffer.flip()
            viewer.loadModelGlb(directBuffer)
            if (viewer.asset == null) throw IOException("Filament tidak dapat membuat asset dari GLB.")
            viewer.transformToUnitCube()
            selectedAnimationIndex = 0
            animationStartNanos = 0L
            firstFrameRendered = false
            resourcesReady = false
            currentModelName = displayName
            updateAnimationChoices(viewer)
            loading = false
            showStatus("Model terbaca • kamera depan +Z / Y-up • menyiapkan render...")
            Log.i(TAG, "GLB passed header check and was submitted to Filament: $displayName, ${bytes.size} bytes")
        } catch (error: Throwable) {
            loading = false
            Log.e(TAG, "GLB display failed", error)
            showStatus("Filament tidak dapat memuat model: ${error.localizedMessage ?: error.javaClass.simpleName}")
        }
    }

    private fun updateAnimationChoices(viewer: ModelViewer) {
        val animator = viewer.animator
        val count = animator?.animationCount ?: 0
        val labels = if (count > 0 && animator != null) {
            (0 until count).map { index ->
                animator.getAnimationName(index).takeIf { it.isNotBlank() } ?: "Animasi ${index + 1}"
            }
        } else {
            listOf("Model tidak memiliki animasi")
        }

        animationSpinner.adapter = ArrayAdapter(
            this,
            android.R.layout.simple_spinner_dropdown_item,
            labels
        )
        animationSpinner.isEnabled = count > 0
        playButton.isEnabled = count > 0
        if (count > 0) {
            selectedAnimationIndex = 0
            animator?.applyAnimation(0, 0f)
            animator?.updateBoneMatrices()
        }
    }

    private fun applySelectedAnimation(viewer: ModelViewer, frameTimeNanos: Long) {
        if (!playbackEnabled) return
        val animator = viewer.animator ?: return
        if (animator.animationCount == 0) return
        if (selectedAnimationIndex !in 0 until animator.animationCount) return

        if (animationStartNanos == 0L) animationStartNanos = frameTimeNanos
        val duration = animator.getAnimationDuration(selectedAnimationIndex).coerceAtLeast(0.001f)
        val elapsedSeconds = (frameTimeNanos - animationStartNanos).toDouble() / 1_000_000_000.0
        animator.applyAnimation(selectedAnimationIndex, (elapsedSeconds % duration).toFloat())
        animator.updateBoneMatrices()
    }

    private fun isGlbFile(file: File): Boolean {
        if (!file.isFile || file.length() < 12L || file.length() > MAX_MODEL_BYTES) return false
        return file.inputStream().use { input ->
            val magic = ByteArray(4)
            input.read(magic) == 4 &&
                magic[0] == 'g'.code.toByte() &&
                magic[1] == 'l'.code.toByte() &&
                magic[2] == 'T'.code.toByte() &&
                magic[3] == 'F'.code.toByte()
        }
    }

    private fun showStatus(message: String) {
        if (::statusView.isInitialized) statusView.text = message
    }

    private fun dp(value: Int): Int = (value * resources.displayMetrics.density).toInt()

    override fun onResume() {
        super.onResume()
        frameLoopActive = true
        rendererWaitStartedAt = SystemClock.uptimeMillis()
        Choreographer.getInstance().removeFrameCallback(frameCallback)
        Choreographer.getInstance().postFrameCallback(frameCallback)
    }

    override fun onPause() {
        frameLoopActive = false
        Choreographer.getInstance().removeFrameCallback(frameCallback)
        super.onPause()
    }

    override fun onDestroy() {
        frameLoopActive = false
        Choreographer.getInstance().removeFrameCallback(frameCallback)
        // ModelViewer 1.71.3 registers a SurfaceView detach listener and calls
        // destroy() itself. Calling destroy() here as well double-frees Filament.
        modelViewer = null
        super.onDestroy()
    }
}

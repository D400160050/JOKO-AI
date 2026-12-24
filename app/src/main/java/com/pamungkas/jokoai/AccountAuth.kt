package com.pamungkas.jokoai

import android.app.Activity
import android.content.Intent
import android.os.Build
import java.util.UUID
import com.google.android.gms.auth.api.signin.GoogleSignIn
import com.google.android.gms.auth.api.signin.GoogleSignInOptions
import com.google.firebase.FirebaseApp
import com.google.firebase.auth.FirebaseAuth
import com.google.firebase.auth.GoogleAuthProvider
import com.google.firebase.functions.FirebaseFunctions

/**
 * Google/Firebase authentication helper.
 * Requires google-services.json and a matching Web OAuth client ID.
 */
object AccountAuth {
    const val REQUEST_GOOGLE_SIGN_IN = 4107

    fun isConfigured(activity: Activity): Boolean {
        val firebaseReady = FirebaseApp.getApps(activity).isNotEmpty()
        val clientIdId = activity.resources.getIdentifier("default_web_client_id", "string", activity.packageName)
        return firebaseReady && clientIdId != 0 &&
            activity.getString(clientIdId).isNotBlank() &&
            !activity.getString(clientIdId).startsWith("REPLACE_")
    }

    fun createSignInIntent(activity: Activity): Intent {
        check(isConfigured(activity)) { "Firebase belum dikonfigurasi. Tambahkan google-services.json dan aktifkan Google Sign-In." }
        val clientId = activity.getString(
            activity.resources.getIdentifier("default_web_client_id", "string", activity.packageName)
        )
        val options = GoogleSignInOptions.Builder(GoogleSignInOptions.DEFAULT_SIGN_IN)
            .requestIdToken(clientId)
            .requestEmail()
            .build()
        return GoogleSignIn.getClient(activity, options).signInIntent
    }

    fun completeSignIn(activity: Activity, data: Intent?, onResult: (Result<String>) -> Unit) {
        GoogleSignIn.getSignedInAccountFromIntent(data)
            .addOnSuccessListener { account ->
                val idToken = account.idToken
                if (idToken.isNullOrBlank()) {
                    onResult(Result.failure(IllegalStateException("Google tidak mengembalikan ID token.")))
                    return@addOnSuccessListener
                }
                val credential = GoogleAuthProvider.getCredential(idToken, null)
                FirebaseAuth.getInstance().signInWithCredential(credential)
                    .addOnSuccessListener { result ->
                        val user = result.user
                        if (user == null) onResult(Result.failure(IllegalStateException("Akun Firebase tidak ditemukan.")))
                        else onResult(Result.success(user.email ?: "Email tidak tersedia"))
                    }
                    .addOnFailureListener { onResult(Result.failure(it)) }
            }
            .addOnFailureListener { onResult(Result.failure(it)) }
    }

    /** Reads server-issued custom claims from a refreshed Firebase ID token. */
    fun accessStatus(onResult: (Result<Pair<String, String>>) -> Unit) {
        val user = FirebaseAuth.getInstance().currentUser
        if (user == null) {
            onResult(Result.failure(IllegalStateException("Belum login.")))
            return
        }
        user.getIdToken(true)
            .addOnSuccessListener { token ->
                val role = token.claims["role"] as? String ?: "belum ditetapkan"
                val status = token.claims["status"] as? String ?: "belum aktif"
                onResult(Result.success(role to status))
            }
            .addOnFailureListener { onResult(Result.failure(it)) }
    }

    fun deviceId(activity: Activity): String {
        val prefs = activity.getSharedPreferences("joko_device", Activity.MODE_PRIVATE)
        val existing = prefs.getString("device_id", null)
        if (!existing.isNullOrBlank()) return existing
        val created = UUID.randomUUID().toString().replace("-", "")
        prefs.edit().putString("device_id", created).apply()
        return created
    }

    fun registerCurrentDevice(activity: Activity, onResult: (Result<Unit>) -> Unit) {
        val label = listOf(Build.MANUFACTURER, Build.MODEL).filter { it.isNotBlank() }
            .joinToString(" ").take(80).ifBlank { "Android device" }
        val user = FirebaseAuth.getInstance().currentUser
        if (user == null) {
            onResult(Result.failure(IllegalStateException("Belum login.")))
            return
        }
        // Owner bootstrap / invite acceptance updates custom claims server-side.
        // Refresh the ID token before the first device registration call.
        user.getIdToken(true)
            .addOnSuccessListener {
                FirebaseFunctions.getInstance().getHttpsCallable("registerDevice")
                    .call(mapOf("deviceId" to deviceId(activity), "label" to label))
                    .addOnSuccessListener { onResult(Result.success(Unit)) }
                    .addOnFailureListener { onResult(Result.failure(it)) }
            }
            .addOnFailureListener { onResult(Result.failure(it)) }
    }

    fun verifyCurrentDevice(activity: Activity, onResult: (Result<Unit>) -> Unit) {
        FirebaseFunctions.getInstance().getHttpsCallable("verifyCurrentDevice")
            .call(mapOf("deviceId" to deviceId(activity)))
            .addOnSuccessListener { onResult(Result.success(Unit)) }
            .addOnFailureListener { onResult(Result.failure(it)) }
    }

    fun listManagedDevices(activity: Activity, uid: String? = null, onResult: (Result<Map<*, *>>) -> Unit) {
        val args = mutableMapOf<String, Any>("deviceId" to deviceId(activity))\n        if (!uid.isNullOrBlank()) args["uid"] = uid
        FirebaseFunctions.getInstance().getHttpsCallable("listManagedDevices")
            .call(args)
            .addOnSuccessListener { result ->
                val data = result.data as? Map<*, *>
                if (data == null) onResult(Result.failure(IllegalStateException("Data perangkat tidak valid.")))
                else onResult(Result.success(data))
            }
            .addOnFailureListener { onResult(Result.failure(it)) }
    }

    fun listManagedAccounts(activity: Activity, onResult: (Result<List<Map<*, *>>>) -> Unit) {
        FirebaseFunctions.getInstance().getHttpsCallable("listManagedAccounts").call(mapOf("deviceId" to deviceId(activity)))
            .addOnSuccessListener { result ->
                val data = result.data as? Map<*, *>
                val accounts = data?.get("accounts") as? List<*>
                if (accounts == null) onResult(Result.failure(IllegalStateException("Daftar akun tidak valid.")))
                else onResult(Result.success(accounts.filterIsInstance<Map<*, *>>()))
            }
            .addOnFailureListener { onResult(Result.failure(it)) }
    }

    fun revokeDevice(activity: Activity, uid: String, targetDeviceId: String, onResult: (Result<Unit>) -> Unit) {
        FirebaseFunctions.getInstance().getHttpsCallable("revokeDevice")
            .call(mapOf("uid" to uid, "deviceId" to targetDeviceId, "requestingDeviceId" to deviceId(activity)))
            .addOnSuccessListener { onResult(Result.success(Unit)) }
            .addOnFailureListener { onResult(Result.failure(it)) }
    }

    fun currentEmail(): String? = FirebaseAuth.getInstance().currentUser?.email

    fun bootstrapOwner(onResult: (Result<Unit>) -> Unit) {
        FirebaseFunctions.getInstance().getHttpsCallable("bootstrapOwner").call()
            .addOnSuccessListener { onResult(Result.success(Unit)) }
            .addOnFailureListener { onResult(Result.failure(it)) }
    }

    fun createSharedUserInvite(activity: Activity, email: String, onResult: (Result<String>) -> Unit) {
        FirebaseFunctions.getInstance().getHttpsCallable("createSharedUserInvite")
            .call(mapOf("email" to email, "deviceId" to deviceId(activity)))
            .addOnSuccessListener { result ->
                val data = result.data as? Map<*, *>
                val url = data?.get("inviteUrl") as? String
                if (url.isNullOrBlank()) onResult(Result.failure(IllegalStateException("Server tidak mengembalikan tautan undangan.")))
                else onResult(Result.success(url))
            }
            .addOnFailureListener { onResult(Result.failure(it)) }
    }

    fun acceptSharedUserInvite(inviteId: String, token: String, onResult: (Result<Unit>) -> Unit) {
        FirebaseFunctions.getInstance().getHttpsCallable("acceptSharedUserInvite")
            .call(mapOf("inviteId" to inviteId, "token" to token))
            .addOnSuccessListener { onResult(Result.success(Unit)) }
            .addOnFailureListener { onResult(Result.failure(it)) }
    }

    fun signOut(activity: Activity, onComplete: () -> Unit = {}) {
        FirebaseAuth.getInstance().signOut()
        GoogleSignIn.getClient(
            activity,
            GoogleSignInOptions.Builder(GoogleSignInOptions.DEFAULT_SIGN_IN).build()
        ).signOut().addOnCompleteListener { onComplete() }
    }
}

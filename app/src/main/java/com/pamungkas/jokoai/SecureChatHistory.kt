package com.pamungkas.jokoai

import android.content.Context
import android.security.keystore.KeyGenParameterSpec
import android.security.keystore.KeyProperties
import android.util.Base64
import java.security.KeyStore
import javax.crypto.Cipher
import javax.crypto.KeyGenerator
import javax.crypto.SecretKey
import javax.crypto.spec.GCMParameterSpec

/** Encrypts locally stored conversation history with an AES/GCM key held by Android Keystore. */
internal object SecureChatHistory {
    private const val PREFS = "joko"
    private const val LEGACY_KEY = "chat_history"
    private const val VALUE_KEY = "chat_history_encrypted"
    private const val IV_KEY = "chat_history_iv"
    private const val ALIAS = "joko_chat_history_v1"

    fun read(context: Context): String? {
        val prefs = context.getSharedPreferences(PREFS, Context.MODE_PRIVATE)
        val encrypted = prefs.getString(VALUE_KEY, null)
        val iv = prefs.getString(IV_KEY, null)

        if (!encrypted.isNullOrBlank() && !iv.isNullOrBlank()) {
            return try {
                val cipher = Cipher.getInstance("AES/GCM/NoPadding")
                cipher.init(
                    Cipher.DECRYPT_MODE,
                    getOrCreateKey(),
                    GCMParameterSpec(128, Base64.decode(iv, Base64.NO_WRAP))
                )
                String(cipher.doFinal(Base64.decode(encrypted, Base64.NO_WRAP)), Charsets.UTF_8)
            } catch (_: Exception) {
                null
            }
        }

        // Migrate existing plaintext history once, then remove the legacy entry.
        val legacy = prefs.getString(LEGACY_KEY, null) ?: return null
        if (legacy.isBlank()) {
            prefs.edit().remove(LEGACY_KEY).apply()
            return null
        }
        return try {
            write(context, legacy)
            prefs.edit().remove(LEGACY_KEY).apply()
            legacy
        } catch (_: Exception) {
            // Keep the legacy value if encryption fails so the user's history is not lost.
            legacy
        }
    }

    fun write(context: Context, value: String) {
        val prefs = context.getSharedPreferences(PREFS, Context.MODE_PRIVATE)
        if (value.isBlank()) {
            prefs.edit().remove(VALUE_KEY).remove(IV_KEY).remove(LEGACY_KEY).apply()
            return
        }
        val cipher = Cipher.getInstance("AES/GCM/NoPadding")
        cipher.init(Cipher.ENCRYPT_MODE, getOrCreateKey())
        val encrypted = Base64.encodeToString(
            cipher.doFinal(value.toByteArray(Charsets.UTF_8)),
            Base64.NO_WRAP
        )
        val iv = Base64.encodeToString(cipher.iv, Base64.NO_WRAP)
        prefs.edit()
            .putString(VALUE_KEY, encrypted)
            .putString(IV_KEY, iv)
            .remove(LEGACY_KEY)
            .apply()
    }

    private fun getOrCreateKey(): SecretKey {
        val store = KeyStore.getInstance("AndroidKeyStore").apply { load(null) }
        (store.getKey(ALIAS, null) as? SecretKey)?.let { return it }
        val generator = KeyGenerator.getInstance(KeyProperties.KEY_ALGORITHM_AES, "AndroidKeyStore")
        generator.init(
            KeyGenParameterSpec.Builder(
                ALIAS,
                KeyProperties.PURPOSE_ENCRYPT or KeyProperties.PURPOSE_DECRYPT
            )
                .setBlockModes(KeyProperties.BLOCK_MODE_GCM)
                .setEncryptionPaddings(KeyProperties.ENCRYPTION_PADDING_NONE)
                .setRandomizedEncryptionRequired(true)
                .build()
        )
        return generator.generateKey()
    }
}

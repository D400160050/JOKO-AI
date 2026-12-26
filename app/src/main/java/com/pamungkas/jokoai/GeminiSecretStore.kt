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

/**
 * Stores the user's Gemini API key encrypted with AES-GCM and an Android Keystore key.
 * No API key is embedded in source control or the APK.
 */
class GeminiSecretStore(context: Context) {
    private val preferences = context.applicationContext.getSharedPreferences(
        "joko_gemini_secret",
        Context.MODE_PRIVATE
    )

    fun hasToken(): Boolean =
        !preferences.getString(ENCRYPTED_KEY, null).isNullOrBlank() &&
            !preferences.getString(IV_KEY, null).isNullOrBlank()

    fun saveToken(token: String) {
        require(token.isNotBlank()) { "API Key tidak boleh kosong." }
        val cipher = Cipher.getInstance(TRANSFORMATION)
        cipher.init(Cipher.ENCRYPT_MODE, getOrCreateKey())
        val encrypted = cipher.doFinal(token.toByteArray(Charsets.UTF_8))
        preferences.edit()
            .putString(IV_KEY, Base64.encodeToString(cipher.iv, Base64.NO_WRAP))
            .putString(ENCRYPTED_KEY, Base64.encodeToString(encrypted, Base64.NO_WRAP))
            .apply()
    }

    fun readToken(): String? {
        val encryptedText = preferences.getString(ENCRYPTED_KEY, null) ?: return null
        val ivText = preferences.getString(IV_KEY, null) ?: return null
        val key = loadKey() ?: return null
        val cipher = Cipher.getInstance(TRANSFORMATION)
        cipher.init(
            Cipher.DECRYPT_MODE,
            key,
            GCMParameterSpec(128, Base64.decode(ivText, Base64.NO_WRAP))
        )
        return String(
            cipher.doFinal(Base64.decode(encryptedText, Base64.NO_WRAP)),
            Charsets.UTF_8
        )
    }

    fun clear() {
        preferences.edit().clear().apply()
        val keyStore = KeyStore.getInstance(ANDROID_KEY_STORE).apply { load(null) }
        if (keyStore.containsAlias(KEY_ALIAS)) keyStore.deleteEntry(KEY_ALIAS)
    }

    private fun getOrCreateKey(): SecretKey {
        loadKey()?.let { return it }
        val generator = KeyGenerator.getInstance(KeyProperties.KEY_ALGORITHM_AES, ANDROID_KEY_STORE)
        generator.init(
            KeyGenParameterSpec.Builder(
                KEY_ALIAS,
                KeyProperties.PURPOSE_ENCRYPT or KeyProperties.PURPOSE_DECRYPT
            )
                .setBlockModes(KeyProperties.BLOCK_MODE_GCM)
                .setEncryptionPaddings(KeyProperties.ENCRYPTION_PADDING_NONE)
                .setRandomizedEncryptionRequired(true)
                .build()
        )
        return generator.generateKey()
    }

    private fun loadKey(): SecretKey? {
        val keyStore = KeyStore.getInstance(ANDROID_KEY_STORE).apply { load(null) }
        return keyStore.getKey(KEY_ALIAS, null) as? SecretKey
    }

    companion object {
        private const val ANDROID_KEY_STORE = "AndroidKeyStore"
        private const val KEY_ALIAS = "joko_gemini_api_key_aes"
        private const val TRANSFORMATION = "AES/GCM/NoPadding"
        private const val IV_KEY = "api_key_iv"
        private const val ENCRYPTED_KEY = "api_key_ciphertext"
    }
}

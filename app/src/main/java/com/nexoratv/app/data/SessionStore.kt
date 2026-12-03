package com.nexoratv.app.data

import android.content.Context
import android.provider.Settings
import java.security.MessageDigest
import java.security.SecureRandom
import java.util.UUID

/**
 * Estado local del aparato: identificador de equipo, sesion de la API,
 * URL de servidor sobrescrita y PIN de control parental.
 */
class SessionStore(context: Context) {

    private val prefs = context.getSharedPreferences("nexora", Context.MODE_PRIVATE)
    private val androidId: String =
        Settings.Secure.getString(context.contentResolver, Settings.Secure.ANDROID_ID) ?: ""

    val deviceId: String
        get() {
            val existing = prefs.getString("deviceId", null)
            if (existing != null && existing.isNotBlank()) return existing
            val created = if (androidId.isNotBlank()) androidId
            else UUID.randomUUID().toString().replace("-", "")
            prefs.edit().putString("deviceId", created).apply()
            return created
        }

    var baseOverride: String?
        get() = prefs.getString("baseOverride", null)
        set(value) {
            prefs.edit().apply {
                if (value.isNullOrBlank()) remove("baseOverride") else putString("baseOverride", value)
            }.apply()
        }

    var userId: String?
        get() = prefs.getString("userId", null)
        set(value) = prefs.edit().putString("userId", value).apply()

    var userToken: String?
        get() = prefs.getString("userToken", null)
        set(value) = prefs.edit().putString("userToken", value).apply()

    var portalCode: String?
        get() = prefs.getString("portalCode", null)
        set(value) = prefs.edit().putString("portalCode", value).apply()

    val hasSession: Boolean
        get() = !userToken.isNullOrBlank() && !userId.isNullOrBlank()

    fun clearSession() {
        prefs.edit().remove("userId").remove("userToken").remove("portalCode").apply()
    }

    // ---------------- Control parental ----------------

    val hasPin: Boolean
        get() = !prefs.getString("pinHash", null).isNullOrBlank()

    fun setPin(pin: String) {
        val salt = ByteArray(16).also { SecureRandom().nextBytes(it) }.toHex()
        prefs.edit().putString("pinSalt", salt).putString("pinHash", hash(pin, salt)).apply()
    }

    fun clearPin() {
        prefs.edit().remove("pinHash").remove("pinSalt").remove("pinFails").apply()
    }

    fun verifyPin(pin: String): Boolean {
        val salt = prefs.getString("pinSalt", null) ?: return false
        val stored = prefs.getString("pinHash", null) ?: return false
        val ok = hash(pin, salt) == stored
        if (ok) {
            prefs.edit().putInt("pinFails", 0).apply()
        } else {
            prefs.edit().putInt("pinFails", prefs.getInt("pinFails", 0) + 1).apply()
        }
        return ok
    }

    val pinFails: Int
        get() = prefs.getInt("pinFails", 0)

    /** Estado desbloqueado en esta sesion de la app (no persiste al cerrar). */
    var adultUnlocked: Boolean = false

    private fun hash(pin: String, salt: String): String =
        MessageDigest.getInstance("SHA-256")
            .digest((salt + "|" + pin).toByteArray())
            .toHex()

    private fun ByteArray.toHex(): String =
        joinToString("") { "%02x".format(it) }
}

package com.nexoratv.app.data

import kotlinx.serialization.json.*

val AppJson: Json = Json { ignoreUnknownKeys = true; isLenient = true; explicitNulls = false }

fun JsonObject.s(key: String): String = (this[key] as? JsonPrimitive)?.contentOrNull ?: ""

fun JsonObject.i(key: String, def: Int = 0): Int =
    (this[key] as? JsonPrimitive)?.contentOrNull?.toIntOrNull() ?: def

fun JsonObject.b(key: String): Boolean {
    val p = this[key] as? JsonPrimitive ?: return false
    if (p.isString) return p.content.equals("true", true) || p.content == "1"
    return p.content == "true" || p.content == "1"
}

fun JsonObject.obj(key: String): JsonObject? = this[key] as? JsonObject

fun JsonObject.arr(key: String): JsonArray? = this[key] as? JsonArray

/** Primer campo no vacio de la lista. Sirve para tolerar variantes del backend. */
fun JsonObject.firstString(vararg keys: String): String {
    for (k in keys) {
        val v = s(k)
        if (v.isNotBlank()) return v
    }
    return ""
}

fun JsonObject.firstArray(vararg keys: String): JsonArray? {
    for (k in keys) {
        val v = arr(k)
        if (v != null && v.isNotEmpty()) return v
    }
    return null
}

fun jsonEscape(value: String): String {
    val sb = StringBuilder(value.length + 8)
    for (c in value) {
        when (c) {
            '\\' -> sb.append("\\\\")
            '"' -> sb.append("\\\"")
            '\n' -> sb.append(" ")
            '\r' -> sb.append(" ")
            '\t' -> sb.append(" ")
            else -> if (c.code >= 0x20) sb.append(c)
        }
    }
    return sb.toString()
}

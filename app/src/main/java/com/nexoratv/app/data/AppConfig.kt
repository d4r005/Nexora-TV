package com.nexoratv.app.data

import android.content.Context
import kotlinx.serialization.json.*

data class OpDef(val path: String, val tpl: String)

/**
 * Configuracion del cliente. Vive en assets/config.json y el usuario puede
 * sobrescribir la URL del servidor desde la pantalla de ajuste inicial
 * (se guarda en SessionStore.baseOverride).
 */
data class AppConfig(
    val base: String,
    val appId: String,
    val appVersion: String,
    val authPath: String,
    val defaultPortal: String,
    val liveUrl: String,
    val vodUrl: String,
    val headers: Map<String, String>,
    val streamHeaders: Map<String, String>,
    val adultCategories: List<String>,
    val columns: Map<String, Int>,
    val pageSize: Int,
    val reauthCodes: Set<String>,
    val ops: Map<String, OpDef>,
) {
    val isPlaceholderBase: Boolean
        get() = base.contains("tudominio.com") || base.contains("example.com")

    companion object {
        fun load(context: Context): AppConfig {
            val raw = context.assets.open("config.json").bufferedReader().use { it.readText() }
            val o = AppJson.parseToJsonElement(raw).jsonObject

            val ops = mutableMapOf<String, OpDef>()
            o.obj("ops")?.forEach { (name, value) ->
                val op = value as? JsonObject ?: return@forEach
                ops[name] = OpDef(path = op.s("path"), tpl = op.s("tpl"))
            }
            val columns = mutableMapOf<String, Int>()
            o.obj("columns")?.forEach { (name, value) ->
                columns[name] = (value as? JsonPrimitive)?.contentOrNull?.toIntOrNull() ?: 0
            }
            val adults = o.arr("adultCategories")?.mapNotNull {
                (it as? JsonPrimitive)?.contentOrNull
            } ?: emptyList()

            return AppConfig(
                base = o.s("base").trimEnd('/'),
                appId = o.s("appId"),
                appVersion = o.s("appVersion"),
                authPath = o.s("authPath").ifBlank { "/auth/device" },
                defaultPortal = o.s("defaultPortal").ifBlank { "principal" },
                liveUrl = o.s("liveUrl"),
                vodUrl = o.s("vodUrl"),
                headers = o.obj("headers").toStringMap(),
                streamHeaders = o.obj("streamHeaders").toStringMap(),
                adultCategories = adults,
                columns = columns,
                pageSize = o.i("pageSize", 48),
                reauthCodes = o.arr("reauthCodes")?.mapNotNull {
                    (it as? JsonPrimitive)?.contentOrNull
                }?.toSet() ?: emptySet(),
                ops = ops,
            )
        }

        private fun JsonObject?.toStringMap(): Map<String, String> {
            if (this == null) return emptyMap()
            val out = mutableMapOf<String, String>()
            forEach { (k, v) -> out[k] = (v as? JsonPrimitive)?.contentOrNull ?: "" }
            return out
        }
    }
}

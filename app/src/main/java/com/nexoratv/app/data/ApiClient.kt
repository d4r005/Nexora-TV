package com.nexoratv.app.data

import android.os.Build
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.withContext
import kotlinx.serialization.json.*
import okhttp3.MediaType.Companion.toMediaType
import okhttp3.OkHttpClient
import okhttp3.Request
import okhttp3.RequestBody.Companion.toRequestBody
import java.util.concurrent.TimeUnit

class ApiException(val code: String, message: String) : Exception(message)

/**
 * Cliente de la API propia. Los endpoints y sus plantillas salen de
 * assets/config.json, igual que en el contrato documentado.
 */
class ApiClient(val config: AppConfig, val store: SessionStore) {

    private val jsonMedia = "application/json; charset=utf-8".toMediaType()

    private val http = OkHttpClient.Builder()
        .connectTimeout(15, TimeUnit.SECONDS)
        .readTimeout(25, TimeUnit.SECONDS)
        .build()

    val base: String
        get() = (store.baseOverride?.takeIf { it.isNotBlank() } ?: config.base).trimEnd('/')

    // ---------------------------------------------------------------- valores

    private fun values(extra: Map<String, String>): Map<String, String> {
        val v = mutableMapOf(
            "userId" to store.userId.orEmpty(),
            "userToken" to store.userToken.orEmpty(),
            "portalCode" to store.portalCode.orEmpty(),
            "deviceId" to store.deviceId,
            "appId" to config.appId,
            "appVersion" to config.appVersion,
            "model" to Build.MODEL.orEmpty(),
            "device" to Build.DEVICE.orEmpty(),
            "brand" to Build.BRAND.orEmpty(),
            "cpu" to Build.SUPPORTED_ABIS.firstOrNull().orEmpty(),
            "osBuild" to Build.VERSION.RELEASE.orEmpty(),
            "sdk" to Build.VERSION.SDK_INT.toString(),
        )
        v.putAll(extra)
        return v
    }

    private fun render(tpl: String, values: Map<String, String>): String {
        var out = tpl
        for ((k, v) in values) {
            // {{#clave}} inserta el valor tal cual (JSON ya armado); {{clave}} lo escapa.
            out = out.replace("{{#$k}}", v)
            out = out.replace("{{$k}}", jsonEscape(v))
        }
        return out
    }

    // ---------------------------------------------------------------- peticion

    private suspend fun post(path: String, body: String): JsonObject = withContext(Dispatchers.IO) {
        val builder = Request.Builder()
            .url(base + path)
            .post(body.toRequestBody(jsonMedia))
        config.headers.forEach { (k, v) -> builder.addHeader(k, v) }
        val response = try {
            http.newCall(builder.build()).execute()
        } catch (e: Exception) {
            throw ApiException("net", e.message ?: "sin conexion con el servidor")
        }
        response.use {
            val text = it.body?.string().orEmpty()
            if (!it.isSuccessful) throw ApiException("http_${it.code}", "el servidor respondio ${it.code}")
            parseEnvelope(text)
        }
    }

    private fun parseEnvelope(text: String): JsonObject {
        val root = runCatching { AppJson.parseToJsonElement(text).jsonObject }.getOrNull()
            ?: throw ApiException("bad_json", "respuesta no es JSON valido")
        val code = root.s("code").ifBlank { root.s("returnCode") }
        if (code.isNotBlank() && code != "0" && code != "200") {
            if (config.reauthCodes.contains(code)) {
                store.clearSession()
                throw ApiException("reauth", "la sesion del equipo expiro")
            }
            val msg = root.s("message").ifBlank { root.s("msg") }
            throw ApiException(code, msg.ifBlank { "el servidor devolvio el codigo $code" })
        }
        return when (val data = root["data"]) {
            is JsonObject -> data
            is JsonArray -> JsonObject(mapOf("list" to data))
            is JsonPrimitive -> if (data.isString && data.content.isNotBlank()) {
                runCatching { AppJson.parseToJsonElement(data.content).jsonObject }
                    .getOrNull() ?: JsonObject(emptyMap())
            } else JsonObject(emptyMap())
            else -> JsonObject(emptyMap())
        }
    }

    // ---------------------------------------------------------------- alta

    suspend fun login(): JsonObject {
        val body = buildJsonObject {
            put("deviceId", store.deviceId)
            put("appId", config.appId)
            put("appVersion", config.appVersion)
            put("model", Build.MODEL.orEmpty())
            put("os", Build.VERSION.RELEASE.orEmpty())
        }.toString()
        val data = post(config.authPath, body)
        val userId = data.s("userId")
        if (userId.isBlank()) throw ApiException("sin_user", "el alta no devolvio userId")
        store.userId = userId
        store.userToken = data.s("userToken")
        store.portalCode = data.s("portalCode").ifBlank { config.defaultPortal }
        return data
    }

    // ---------------------------------------------------------------- operaciones

    suspend fun op(name: String, args: Map<String, String> = emptyMap()): JsonObject {
        val def = config.ops[name] ?: throw ApiException("missing_op", "la operacion $name no esta en config.json")
        val body = render(def.tpl, values(args))
        return post(def.path, body)
    }

    /** Prueba rapida de que la URL configurada responde. */
    suspend fun ping(): Result<String> = runCatching {
        if (config.ops.isEmpty()) throw ApiException("config", "config.json sin operaciones")
        post(config.authPath, buildJsonObject {
            put("deviceId", store.deviceId)
            put("appId", config.appId)
            put("appVersion", config.appVersion)
            put("model", Build.MODEL.orEmpty())
            put("os", Build.VERSION.RELEASE.orEmpty())
        }.toString())
        base
    }
}

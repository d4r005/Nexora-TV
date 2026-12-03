package com.nexoratv.app.data

import kotlinx.serialization.json.*

data class Category(val id: Int, val name: String, val adult: Boolean)

data class LiveChannel(
    val id: String,
    val name: String,
    val image: String,
    val playCode: String,
    val locked: Boolean,
)

data class VodItem(
    val id: String,
    val name: String,
    val poster: String,
    val year: String,
    val codec: String,
    val locked: Boolean,
)

data class Episode(
    val contentId: String,
    val season: Int,
    val number: Int,
    val name: String,
)

data class Program(
    val name: String,
    val description: String,
    val startMillis: Long,
    val endMillis: Long,
)

data class StreamTarget(val url: String, val headers: Map<String, String>)

// ------------------------------------------------------------------ parseo

fun parseCategories(root: JsonObject, adultTags: List<String>): List<Category> {
    val array = root.firstArray("childColumnList", "list", "columnList") ?: return emptyList()
    return array.mapNotNull { element ->
        val o = element as? JsonObject ?: return@mapNotNull null
        val name = o.firstString("name", "columnName", "title")
        val id = o.s("columnId").toIntOrNull()
            ?: o.s("id").toIntOrNull()
            ?: return@mapNotNull null
        Category(id = id, name = name.ifBlank { "Categoria $id" }, adult = o.isAdult(adultTags))
    }
}

private fun JsonObject.isAdult(tags: List<String>): Boolean {
    if (b("adult") || b("isAdult")) return true
    if (s("rating") == "18") return true
    val name = firstString("name", "columnName", "title").lowercase()
    return tags.any { it.isNotBlank() && name.contains(it.lowercase()) }
}

fun parseChannels(root: JsonObject): List<LiveChannel> {
    val array = root.firstArray("channelList", "liveList", "list") ?: return emptyList()
    return array.mapNotNull { element ->
        val o = element as? JsonObject ?: return@mapNotNull null
        val id = o.firstString("id", "channelCode", "playCode")
        if (id.isBlank()) return@mapNotNull null
        LiveChannel(
            id = id,
            name = o.firstString("name", "channelName", "title").ifBlank { id },
            image = o.imageUrl(),
            playCode = o.firstString("playCode", "channelCode", "id"),
            locked = o.b("isLock") || o.s("restricted") == "1" || o.b("restricted"),
        )
    }
}

fun parseVod(root: JsonObject): List<VodItem> {
    val out = LinkedHashMap<String, VodItem>()
    val rows = root.firstArray("recommendList", "assetList", "list")
    if (rows == null) return emptyList()
    for (row in rows) {
        val assets = when (row) {
            is JsonObject -> (row.arr("assetList") ?: JsonArray(listOf(row)))
            else -> JsonArray(emptyList())
        }
        for (asset in assets) {
            val o = asset as? JsonObject ?: continue
            val id = o.firstString("contentId", "id", "contentCode")
            if (id.isBlank() || out.containsKey(id)) continue
            out[id] = VodItem(
                id = id,
                name = o.firstString("name", "title", "contentName").ifBlank { id },
                poster = o.imageUrl(),
                year = o.firstString("year", "releaseYear", "publishDate").take(4),
                codec = o.firstString("videoCodec", "codec", "definition").uppercase(),
                locked = o.b("isLock") || o.s("restricted") == "1" || o.b("restricted"),
            )
        }
    }
    return out.values.toList()
}

private fun JsonObject.imageUrl(): String {
    val direct = firstString("showIconUrl", "posterUrl", "showPosterUrl", "poster", "image", "icon")
    if (direct.isNotBlank()) return direct
    val posters = arr("posterList") ?: return ""
    var first = ""
    var icon = ""
    for (p in posters) {
        val o = p as? JsonObject ?: continue
        val url = o.firstString("fileUrl", "url")
        if (url.isBlank()) continue
        if (first.isBlank()) first = url
        if (o.s("fileType") == "icon") icon = url
    }
    return icon.ifBlank { first }
}

fun parseEpisodes(root: JsonObject): List<Episode> {
    val array = root.firstArray("episodeList", "episodes", "list") ?: return emptyList()
    return array.mapNotNull { element ->
        val o = element as? JsonObject ?: return@mapNotNull null
        val id = o.firstString("contentId", "id", "episodeId")
        if (id.isBlank()) return@mapNotNull null
        Episode(
            contentId = id,
            season = o.i("seasonNum").let { if (it > 0) it else o.i("season", 1).coerceAtLeast(1) },
            number = o.i("episodeNum").let { if (it > 0) it else o.i("episode", 1).coerceAtLeast(1) },
            name = o.firstString("name", "episodeName", "title").ifBlank { "Episodio" },
        )
    }
}

fun parsePrograms(root: JsonObject): List<Program> {
    val array = root.firstArray("programList", "epgList", "list") ?: return emptyList()
    return array.mapNotNull { element ->
        val o = element as? JsonObject ?: return@mapNotNull null
        val name = o.firstString("name", "programName", "title")
        if (name.isBlank()) return@mapNotNull null
        Program(
            name = name,
            description = o.firstString("description", "desc", "synopsis"),
            startMillis = o.time("startTime", "startTimeMs", "beginTime"),
            endMillis = o.time("endTime", "endTimeMs", "stopTime"),
        )
    }.sortedBy { it.startMillis }
}

/** Acepta epoch en segundos o milisegundos. */
private fun JsonObject.time(vararg keys: String): Long {
    for (k in keys) {
        val raw = s(k)
        if (raw.isBlank()) continue
        val value = raw.toLongOrNull() ?: continue
        return if (value < 10_000_000_000L) value * 1000L else value
    }
    return 0L
}

fun parseStream(root: JsonObject, template: String, baseHeaders: Map<String, String>): StreamTarget {
    val code = root.firstString("playCode", "mediaCode", "contentId")
    var host = ""
    var contentAuth = ""
    val cdn = root.arr("cdn_list")?.firstOrNull { it is JsonObject } as? JsonObject
    if (cdn != null) {
        host = cdn.firstString("main_addr", "mainAddr")
        val urls = cdn.arr("url_list")
        val firstUrl = urls?.firstOrNull() as? JsonObject
        contentAuth = firstUrl?.firstString("url", "authUrl").orEmpty()
    }
    // {{origin}} conserva el esquema que devuelve el CDN (http o https); {{host}} solo el host.
    val rawOrigin = host.trimEnd('/')
    val origin = when {
        rawOrigin.isBlank() -> ""
        rawOrigin.startsWith("http://") || rawOrigin.startsWith("https://") -> rawOrigin
        else -> "https://$rawOrigin"
    }
    val url = template
        .replace("{{origin}}", origin)
        .replace("{{host}}", rawOrigin.replace("https://", "").replace("http://", "").trimEnd('/'))
        .replace("{{code}}", code)
    val headers = LinkedHashMap(baseHeaders)
    if (contentAuth.isNotBlank()) headers["Content-Auth"] = contentAuth
    val license = root.firstString("license")
    if (license.isNotBlank()) headers["Content-License"] = license
    return StreamTarget(url = url, headers = headers)
}

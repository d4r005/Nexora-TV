package com.nexoratv.app.ui

/** Vista unificada de un canal o de un titulo del catalogo. */
data class Tile(
    val id: String,
    val title: String,
    val image: String,
    val subtitle: String = "",
    val locked: Boolean = false,
    val isLive: Boolean = false,
    val playCode: String = "",
)

enum class Section(
    val label: String,
    val columnKey: String,
    val isLive: Boolean,
    val tag: String,
) {
    LIVE("TV en vivo", "vivo", true, ""),
    MOVIES("Peliculas", "vodVod", false, "movie"),
    SERIES("Series", "vodVod", false, "series"),
    KIDS("Infantil", "kidsVod", false, "kids"),
    ANIME("Anime", "animeVod", false, "anime"),
}

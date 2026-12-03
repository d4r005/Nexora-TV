package com.nexoratv.app.data

class Repository(private val api: ApiClient, private val config: AppConfig) {

    suspend fun categories(columnKey: String): List<Category> {
        val columnId = config.columns[columnKey] ?: 0
        val data = api.op("columns", mapOf("columnId" to columnId.toString()))
        return parseCategories(data, config.adultCategories)
    }

    suspend fun live(columnId: Int): List<LiveChannel> {
        val data = api.op("channels", mapOf("columnId" to columnId.toString()))
        return parseChannels(data)
    }

    suspend fun vod(columnKey: String, page: Int = 1, tag: String = ""): List<VodItem> {
        val columnId = config.columns[columnKey] ?: 0
        val data = api.op(
            "filter",
            mapOf(
                "columnId" to columnId.toString(),
                "pageNum" to page.toString(),
                "pageSize" to config.pageSize.toString(),
                "tags" to tag,
            ),
        )
        return parseVod(data)
    }

    suspend fun search(query: String): List<VodItem> {
        val data = api.op("search", mapOf("keyword" to query, "pageSize" to config.pageSize.toString()))
        return parseVod(data)
    }

    suspend fun episodes(item: VodItem): List<Episode> {
        val data = api.op("itemData", mapOf("contentId" to item.id))
        return parseEpisodes(data)
    }

    suspend fun epg(channelCode: String): List<Program> {
        val data = api.op("epg", mapOf("channelCode" to channelCode))
        return parsePrograms(data)
    }

    suspend fun playLive(channel: LiveChannel): StreamTarget {
        val data = api.op("startPlayLive", mapOf("playCode" to channel.playCode))
        return parseStream(data, config.liveUrl, config.streamHeaders)
    }

    suspend fun playVodEpisode(series: VodItem, episode: Episode, columnKey: String): StreamTarget {
        val columnId = config.columns[columnKey] ?: 0
        val data = api.op(
            "playVodEp",
            mapOf(
                "contentId" to episode.contentId,
                "seriesContentId" to series.id,
                "columnId" to columnId.toString(),
                "episodes" to "[${episode.number}]",
            ),
        )
        return parseStream(data, config.vodUrl, config.streamHeaders)
    }

    suspend fun playVod(item: VodItem, columnKey: String): StreamTarget {
        val columnId = config.columns[columnKey] ?: 0
        val data = api.op(
            "playVod",
            mapOf("contentId" to item.id, "columnId" to columnId.toString()),
        )
        return parseStream(data, config.vodUrl, config.streamHeaders)
    }
}

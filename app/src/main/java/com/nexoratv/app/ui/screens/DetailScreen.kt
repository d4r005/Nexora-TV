package com.nexoratv.app.ui.screens

import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.clickable
import androidx.compose.foundation.focusable
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.LazyRow
import androidx.compose.foundation.lazy.items
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material3.CircularProgressIndicator
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.focus.onFocusChanged
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.SolidColor
import androidx.compose.ui.layout.ContentScale
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.dp
import coil.compose.AsyncImage
import com.nexoratv.app.data.Episode
import com.nexoratv.app.data.Program
import com.nexoratv.app.ui.Tile
import com.nexoratv.app.ui.theme.Accent
import com.nexoratv.app.ui.theme.BrandGradient
import com.nexoratv.app.ui.theme.LayoutInfo
import com.nexoratv.app.ui.theme.Surface1
import com.nexoratv.app.ui.theme.Surface2
import com.nexoratv.app.ui.theme.TextDim
import com.nexoratv.app.ui.theme.TextPrimary
import java.text.SimpleDateFormat
import java.util.Date
import java.util.Locale

@Composable
fun DetailScreen(
    layout: LayoutInfo,
    tile: Tile,
    loadingDetail: Boolean,
    episodes: List<Episode>,
    seasons: List<Int>,
    selectedSeason: Int,
    epg: List<Program>,
    onSelectSeason: (Int) -> Unit,
    onPlay: () -> Unit,
    onPlayEpisode: (Episode) -> Unit,
    onBack: () -> Unit,
) {
    val wide = layout.kind != com.nexoratv.app.ui.theme.LayoutKind.PHONE || layout.isLandscape
    Row(
        modifier = Modifier
            .fillMaxSize()
            .padding(layout.horizontalPadding.dp),
        horizontalArrangement = Arrangement.spacedBy(28.dp),
    ) {
        AsyncImage(
            model = tile.image,
            contentDescription = tile.title,
            contentScale = ContentScale.Crop,
            modifier = Modifier
                .width(if (wide) 300.dp else 150.dp)
                .aspectRatio(2f / 3f)
                .clip(RoundedCornerShape(12.dp))
                .background(Surface1)
                .align(Alignment.CenterVertically),
        )
        Column(
            modifier = Modifier
                .weight(1f)
                .fillMaxHeight(),
        ) {
            Spacer(Modifier.height(24.dp))
            Text(tile.title, style = MaterialTheme.typography.displaySmall, color = TextPrimary)
            if (tile.subtitle.isNotBlank()) {
                Spacer(Modifier.height(6.dp))
                Text(tile.subtitle, style = MaterialTheme.typography.bodyLarge, color = TextDim)
            }
            Spacer(Modifier.height(18.dp))
            Row(horizontalArrangement = Arrangement.spacedBy(12.dp)) {
                ActionButton(
                    label = if (tile.isLive) "Ver en vivo" else "Reproducir",
                    primary = true,
                    onClick = onPlay,
                )
                ActionButton(label = "Volver", primary = false, onClick = onBack)
            }

            if (tile.isLive) {
                EpgSection(epg = epg)
            } else {
                EpisodesSection(
                    loading = loadingDetail,
                    episodes = episodes,
                    seasons = seasons,
                    selectedSeason = selectedSeason,
                    onSelectSeason = onSelectSeason,
                    onPlayEpisode = onPlayEpisode,
                )
            }
        }
    }
}

// ------------------------------------------------------------------- episodios

@Composable
private fun EpisodesSection(
    loading: Boolean,
    episodes: List<Episode>,
    seasons: List<Int>,
    selectedSeason: Int,
    onSelectSeason: (Int) -> Unit,
    onPlayEpisode: (Episode) -> Unit,
) {
    Spacer(Modifier.height(24.dp))
    when {
        loading -> {
            Row(verticalAlignment = Alignment.CenterVertically) {
                CircularProgressIndicator(color = Accent, modifier = Modifier.size(18.dp), strokeWidth = 2.dp)
                Spacer(Modifier.width(10.dp))
                Text("Buscando episodios...", style = MaterialTheme.typography.bodyMedium, color = TextDim)
            }
        }

        episodes.isEmpty() -> Unit

        else -> {
            Text("Episodios", style = MaterialTheme.typography.titleLarge, color = TextPrimary)
            if (seasons.size > 1) {
                Spacer(Modifier.height(10.dp))
                LazyRow(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                    items(seasons) { season ->
                        var focused by remember { mutableStateOf(false) }
                        val active = season == selectedSeason
                        Text(
                            text = "Temporada $season",
                            style = MaterialTheme.typography.bodyLarge,
                            color = if (active || focused) TextPrimary else TextDim,
                            modifier = Modifier
                                .onFocusChanged { focused = it.isFocused }
                                .focusable()
                                .clip(RoundedCornerShape(20.dp))
                                .background(
                                    if (active) BrandGradient
                                    else SolidColor(if (focused) Surface2 else Surface1)
                                )
                                .clickable { onSelectSeason(season) }
                                .padding(horizontal = 16.dp, vertical = 8.dp),
                        )
                    }
                }
            }
            Spacer(Modifier.height(12.dp))
            LazyColumn(
                verticalArrangement = Arrangement.spacedBy(8.dp),
                contentPadding = PaddingValues(bottom = 24.dp),
                modifier = Modifier.fillMaxWidth(),
            ) {
                items(
                    episodes.filter { it.season == selectedSeason }.sortedBy { it.number },
                    key = { it.contentId },
                ) { episode ->
                    EpisodeRow(episode = episode, onClick = { onPlayEpisode(episode) })
                }
            }
        }
    }
}

@Composable
private fun EpisodeRow(episode: Episode, onClick: () -> Unit) {
    var focused by remember { mutableStateOf(false) }
    val shape = RoundedCornerShape(10.dp)
    Row(
        verticalAlignment = Alignment.CenterVertically,
        modifier = Modifier
            .fillMaxWidth()
            .onFocusChanged { focused = it.isFocused }
            .focusable()
            .clip(shape)
            .background(if (focused) Surface2 else Surface1)
            .border(
                width = 2.dp,
                brush = if (focused) BrandGradient else SolidColor(Color.Transparent),
                shape = shape,
            )
            .clickable { onClick() }
            .padding(horizontal = 14.dp, vertical = 12.dp),
    ) {
        Text(
            text = "T${episode.season} E${episode.number}",
            style = MaterialTheme.typography.labelSmall,
            color = Accent,
            modifier = Modifier.width(64.dp),
        )
        Text(
            text = episode.name,
            style = MaterialTheme.typography.bodyLarge,
            color = if (focused) TextPrimary else TextDim,
            maxLines = 1,
            overflow = TextOverflow.Ellipsis,
        )
    }
}

// ------------------------------------------------------------------------- EPG

@Composable
private fun EpgSection(epg: List<Program>) {
    if (epg.isEmpty()) return
    Spacer(Modifier.height(24.dp))
    Text("Programacion", style = MaterialTheme.typography.titleLarge, color = TextPrimary)
    Spacer(Modifier.height(10.dp))
    val format = remember { SimpleDateFormat("HH:mm", Locale.getDefault()) }
    val now = System.currentTimeMillis()
    LazyColumn(
        verticalArrangement = Arrangement.spacedBy(6.dp),
        contentPadding = PaddingValues(bottom = 24.dp),
        modifier = Modifier.fillMaxWidth(),
    ) {
        items(epg, key = { "${it.startMillis}-${it.name}" }) { program ->
            val live = now in program.startMillis until program.endMillis
            Row(
                verticalAlignment = Alignment.CenterVertically,
                modifier = Modifier
                    .fillMaxWidth()
                    .clip(RoundedCornerShape(8.dp))
                    .background(if (live) Surface2 else Surface1)
                    .padding(horizontal = 14.dp, vertical = 10.dp),
            ) {
                Text(
                    text = format.format(Date(program.startMillis)),
                    style = MaterialTheme.typography.labelSmall,
                    color = if (live) Accent else TextDim,
                    modifier = Modifier.width(56.dp),
                )
                Text(
                    text = program.name,
                    style = MaterialTheme.typography.bodyLarge,
                    color = TextPrimary,
                    maxLines = 1,
                    overflow = TextOverflow.Ellipsis,
                    modifier = Modifier.weight(1f),
                )
                if (live) {
                    Text(
                        text = "AHORA",
                        style = MaterialTheme.typography.labelSmall,
                        color = Color.White,
                        modifier = Modifier
                            .clip(RoundedCornerShape(4.dp))
                            .background(BrandGradient)
                            .padding(horizontal = 8.dp, vertical = 2.dp),
                    )
                }
            }
        }
    }
}

@Composable
private fun ActionButton(label: String, primary: Boolean, onClick: () -> Unit) {
    Text(
        text = label,
        style = MaterialTheme.typography.titleMedium,
        color = TextPrimary,
        modifier = Modifier
            .clip(RoundedCornerShape(8.dp))
            .background(if (primary) BrandGradient else SolidColor(Surface2))
            .focusable()
            .clickable { onClick() }
            .padding(horizontal = 26.dp, vertical = 14.dp),
    )
}

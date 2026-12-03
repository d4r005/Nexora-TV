package com.nexoratv.app.ui.components

import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.clickable
import androidx.compose.foundation.focusable
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Text
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.focus.onFocusChanged
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.layout.ContentScale
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.dp
import coil.compose.AsyncImage
import com.nexoratv.app.ui.Tile
import com.nexoratv.app.ui.theme.Accent
import com.nexoratv.app.ui.theme.Surface1
import com.nexoratv.app.ui.theme.Surface2
import com.nexoratv.app.ui.theme.TextDim
import com.nexoratv.app.ui.theme.TextPrimary

@Composable
fun MediaTile(
    tile: Tile,
    modifier: Modifier = Modifier,
    onOpen: (Tile) -> Unit,
) {
    var focused by remember { mutableStateOf(false) }
    val shape = RoundedCornerShape(10.dp)

    Column(
        modifier = modifier
            .onFocusChanged { focused = it.isFocused }
            .focusable()
            .clip(shape)
            .background(if (focused) Surface2 else Surface1)
            .border(width = if (focused) 2.dp else 0.dp, color = if (focused) Accent else Color.Transparent, shape = shape)
            .clickable { onOpen(tile) }
            .padding(6.dp),
    ) {
        Box(
            modifier = Modifier
                .fillMaxWidth()
                .aspectRatio(if (tile.isLive) 16f / 9f else 2f / 3f)
                .clip(RoundedCornerShape(6.dp))
                .background(Color(0xFF14161D)),
            contentAlignment = Alignment.Center,
        ) {
            if (tile.image.isNotBlank()) {
                AsyncImage(
                    model = tile.image,
                    contentDescription = tile.title,
                    contentScale = if (tile.isLive) ContentScale.Fit else ContentScale.Crop,
                    modifier = Modifier.fillMaxSize(),
                )
            } else {
                Text(tile.title.take(2), style = MaterialTheme.typography.titleLarge, color = TextDim)
            }
            if (tile.isLive) {
                Text(
                    text = "EN VIVO",
                    style = MaterialTheme.typography.labelSmall,
                    color = Color.White,
                    modifier = Modifier
                        .align(Alignment.TopStart)
                        .padding(6.dp)
                        .background(Accent, RoundedCornerShape(4.dp))
                        .padding(horizontal = 6.dp, vertical = 2.dp),
                )
            }
            if (tile.locked) {
                Text(
                    text = "PIN",
                    style = MaterialTheme.typography.labelSmall,
                    color = Color.White,
                    modifier = Modifier
                        .align(Alignment.TopEnd)
                        .padding(6.dp)
                        .background(Color(0xCC090B11), RoundedCornerShape(4.dp))
                        .padding(horizontal = 6.dp, vertical = 2.dp),
                )
            }
        }
        Spacer(Modifier.height(6.dp))
        Text(
            text = tile.title,
            style = MaterialTheme.typography.bodyLarge,
            color = TextPrimary,
            maxLines = 1,
            overflow = TextOverflow.Ellipsis,
        )
        if (tile.subtitle.isNotBlank()) {
            Text(
                text = tile.subtitle,
                style = MaterialTheme.typography.bodyMedium,
                maxLines = 1,
                overflow = TextOverflow.Ellipsis,
            )
        }
    }
}
